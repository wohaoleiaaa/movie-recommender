"""
离线推荐效果评估脚本

功能：
  1. 从数据库加载电影和用户评分数据
  2. 对每个用户固定抽取 3 条正样本进入测试集，其余归训练集（支持多次随机重复）
  3. 仅使用训练集构建推荐模型，测试集不参与训练
  4. 对内容推荐、ItemCF、SVD、混合推荐四种策略分别生成 Top-5 推荐
  5. 统计推荐结果与测试集正样本（rating >= 7）的命中情况
  6. 计算 Precision@5、Recall@5、Hit Rate@5
  7. 输出整齐的对比表格


注意事项：
  - 本脚本不修改全局推荐引擎状态，不影响系统正常运行
  - 每次随机划分都会重新构建独立的推荐模型状态
"""

import sys
import os

# 确保项目根目录在 sys.path 中，方便导入项目模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd

from recommenders.engine import (
    _build_state,
    _normalize_score_series,
    build_content_seed_weights,
    get_content_scores,
    get_content_recommendations,
    hybrid_recommend,
    POSITIVE_PREFERENCE_RATING,
)
from db import get_sqlalchemy_engine

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------
TOP_N = 5                 # 推荐列表长度（小数据集用 Top-5）
TEST_POS_COUNT = 3        # 每个用户测试集中保留的正样本数量
N_REPEATS = 5             # 随机划分重复次数（用于计算均值 ± 标准差）
RANDOM_SEED_BASE = 42     # 基础随机种子（每次重复递增）
EVAL_USER_IDS = list(range(32, 42))  # 用户 A~J 的 user_id：32~41

# 四种待评估的推荐策略
ALGORITHMS = {
    "内容推荐 (Content)": "content",
    "ItemCF": "itemcf",
    "SVD": "svd",
    "混合推荐 (Hybrid)": "hybrid",
}


# ---------------------------------------------------------------------------
# 1. 数据加载
# ---------------------------------------------------------------------------
def load_all_data():
    """
    从数据库加载所有上架电影和用户评分。

    Returns:
        movies_df  (pd.DataFrame): 字段包含 movie_id, title, genres 等
        ratings_df (pd.DataFrame): 字段包含 user_id, movie_id, rating
    """
    sql_engine = get_sqlalchemy_engine()

    # 加载上架电影
    movies_df = pd.read_sql(
        """
        SELECT movie_id, title, genres, release_date, director, actors,
               description, avg_rating, rating_count
        FROM movie
        WHERE status = 1
        """,
        sql_engine,
    )

    # 加载所有用户评分
    ratings_df = pd.read_sql(
        "SELECT user_id, movie_id, rating FROM user_rating", sql_engine
    )

    print(f"已加载 {len(movies_df)} 部电影, {len(ratings_df)} 条评分记录")
    return movies_df, ratings_df


# ---------------------------------------------------------------------------
# 2. 训练 / 测试集划分
# ---------------------------------------------------------------------------
def split_train_test(user_ratings, test_pos_count=TEST_POS_COUNT, random_seed=None):
    """
    对单个用户的评分进行划分，优先保证训练集充足。

    策略：
      1. 从正样本（rating >= 7）中随机抽取 test_pos_count 条进入测试集
      2. 若正样本不足 test_pos_count，则全部正样本进入测试集
      3. 负样本全部留在训练集，避免稀释训练集的正向信号
      4. 训练集过小会导致推荐模型无法学习 —— 此策略将绝大多数评分留给训练

    Args:
        user_ratings (pd.DataFrame): 该用户的所有评分
        test_pos_count (int): 测试集中应包含的正样本数量
        random_seed (int): 随机种子

    Returns:
        train (pd.DataFrame), test (pd.DataFrame)
    """
    rng = np.random.RandomState(random_seed)

    # 分离正 / 负样本
    pos_mask = user_ratings["rating"] >= POSITIVE_PREFERENCE_RATING
    pos_indices = user_ratings[pos_mask].index.tolist()
    neg_indices = user_ratings[~pos_mask].index.tolist()

    # 从正样本中随机抽取 test_pos_count 条放入测试集
    n_pos_test = min(test_pos_count, len(pos_indices))
    if n_pos_test > 0:
        test_pos_indices = rng.choice(pos_indices, size=n_pos_test, replace=False).tolist()
    else:
        test_pos_indices = []

    # 负样本全留训练集
    test_indices = test_pos_indices
    train_indices = [i for i in user_ratings.index if i not in set(test_indices)]

    return user_ratings.loc[train_indices], user_ratings.loc[test_indices]


# ---------------------------------------------------------------------------
# 3. 构建独立的推荐状态（不污染全局）
# ---------------------------------------------------------------------------
def build_eval_state(movies_df, train_ratings_df):
    """
    仅使用训练集评分 + 全部电影数据，构建一个隔离的推荐状态字典。

    该状态不会写入 engine 的全局变量，因此不会影响正在运行的 Flask 服务。

    Args:
        movies_df (pd.DataFrame): 全部上架电影
        train_ratings_df (pd.DataFrame): 训练集评分

    Returns:
        state (dict): 包含 movies, ratings, user_movie_matrix,
                      item_sim_matrix, svd_pred_df, content_sim_matrix 等
    """
    empty_tags = pd.DataFrame(columns=["user_id", "movie_id", "tag"])
    state = _build_state(movies_df, train_ratings_df, empty_tags)
    return state


# ---------------------------------------------------------------------------
# 4. ItemCF 推荐
# ---------------------------------------------------------------------------
def recommend_itemcf(user_id, state, top_n=TOP_N):
    """
    基于物品的协同过滤（ItemCF）。

    使用训练集构建的物品相似度矩阵，对目标用户未评分的电影打分，
    返回预测分最高的 Top-N 电影 ID 列表。

    评分公式（标准 ItemCF）：
        score(i) = Σ [sim(i, j) × rating(j)] / Σ sim(i, j)
    其中 j 遍历用户已评分的电影。
    """
    movies_df = state["movies"]
    user_movie_matrix_df = state["user_movie_matrix"]
    item_sim_matrix_arr = state["item_sim_matrix"]
    item_movie_id_to_idx_map = state["item_movie_id_to_idx"]

    if user_id not in user_movie_matrix_df.index or len(item_sim_matrix_arr) == 0:
        return []

    active_movie_ids = set(movies_df["movie_id"].tolist())

    # 获取用户已评分的电影及评分
    user_ratings = user_movie_matrix_df.loc[user_id]
    watched = user_ratings[user_ratings > 0]

    scores = np.zeros(item_sim_matrix_arr.shape[0])
    sim_sums = np.zeros(item_sim_matrix_arr.shape[0])

    for movie_id, rating in watched.items():
        if movie_id in item_movie_id_to_idx_map:
            idx = item_movie_id_to_idx_map[movie_id]
            scores += item_sim_matrix_arr[idx] * float(rating)
            sim_sums += item_sim_matrix_arr[idx]

    # 避免除零
    sim_sums[sim_sums == 0] = 1.0
    scores = scores / sim_sums

    # 构建 (索引, 分数) 列表并排序
    movie_scores = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)

    # 排除已评分电影，取 Top-N
    watched_set = set(watched.index.tolist())
    result = []
    for idx, score in movie_scores:
        if score <= 0:
            continue
        movie_id = user_movie_matrix_df.columns[idx]
        if movie_id in active_movie_ids and movie_id not in watched_set:
            result.append(movie_id)
        if len(result) >= top_n:
            break

    return result


# ---------------------------------------------------------------------------
# 5. SVD 推荐
# ---------------------------------------------------------------------------
def recommend_svd(user_id, state, top_n=TOP_N):
    """
    基于 TruncatedSVD 矩阵分解的推荐。

    使用训练集训练的 SVD 模型重构评分矩阵，取出目标用户的预测评分，
    排除已评分电影后返回 Top-N。

    注意：SVD 需要足够的用户数和电影数才能分解出有效隐因子，
    当训练集过小时可能返回空列表。
    """
    movies_df = state["movies"]
    svd_pred_df_local = state["svd_pred_df"]

    if len(svd_pred_df_local) == 0 or user_id not in svd_pred_df_local.index:
        return []

    active_movie_ids = set(movies_df["movie_id"].tolist())

    # 获取该用户的 SVD 预测评分
    user_preds = svd_pred_df_local.loc[user_id].astype(float)

    # 排除训练集中已评分的电影
    train_ratings = state["ratings"]
    watched = train_ratings[train_ratings["user_id"] == user_id]["movie_id"].tolist()
    user_preds = user_preds.drop(watched, errors="ignore")

    # 只保留上架电影
    user_preds = user_preds[user_preds.index.isin(active_movie_ids)]

    # 取预测分最高的 Top-N
    top_preds = user_preds.sort_values(ascending=False).head(top_n)
    return top_preds.index.tolist()


# ---------------------------------------------------------------------------
# 6. 基于内容的推荐
# ---------------------------------------------------------------------------
def recommend_content(user_id, state, top_n=TOP_N):
    """
    基于内容的推荐（Content-Based）。

    1. 从训练集评分 >= 7 的电影构建种子权重
    2. 用 TF-IDF 内容相似度矩阵传播种子权重
    3. 排除已评分电影，返回 Top-N

    注意：不传入偏好加权参数，保持算法间公平对比。
    """
    ratings_df = state["ratings"]

    # 从训练集构建种子（仅用 >=7 的高分电影作为正向种子）
    seed_weights = build_content_seed_weights(user_id, ratings_df)

    # 已评分电影需要在推荐时排除
    user_rated = ratings_df[ratings_df["user_id"] == user_id]
    exclude_ids = user_rated["movie_id"].tolist() if len(user_rated) > 0 else None

    if not seed_weights:
        return []

    return get_content_recommendations(
        seed_movie_weights=seed_weights,
        top_n=top_n,
        exclude_movie_ids=exclude_ids,
        state=state,
        # 不传入偏好，保持算法间公平对比
        preferred_genres="",
        era_preference="all",
    )


# ---------------------------------------------------------------------------
# 7. 混合推荐
# ---------------------------------------------------------------------------
def recommend_hybrid(user_id, state, top_n=TOP_N):
    """
    混合推荐（Hybrid）：ItemCF + SVD + Content 动态加权融合。

    权重策略（继承 engine.hybrid_recommend 的逻辑）：
      - 用户评分 < 5 条：Content 80%, ItemCF 10%, SVD 10%
      - 用户评分 >= 5 条：ItemCF 40%, SVD 40%, Content 20%

    三路分数各自 min-max 归一化后加权求和，返回 Top-N。
    """
    return hybrid_recommend(
        user_id=user_id,
        top_n=top_n,
        state=state,
        content_seed_weights=None,   # 让函数内部从 state["ratings"] 构建
        exclude_movie_ids=None,      # 让函数内部从 state["ratings"] 构建
        preferred_genres="",
        era_preference="all",
    )


# ---------------------------------------------------------------------------
# 8. 指标计算
# ---------------------------------------------------------------------------
def compute_metrics(recommended_ids, test_positive_ids, top_n=TOP_N):
    """
    计算单次推荐的评估指标。

    Args:
        recommended_ids (list): 推荐系统返回的电影 ID 列表（有序）
        test_positive_ids (set): 测试集中用户喜欢（rating >= 7）的电影 ID 集合
        top_n (int): 截断长度

    Returns:
        dict: {
            "precision": Precision@N,
            "recall":    Recall@N,
            "hit":       1 或 0（Hit Rate 的分子），
            "hits":      命中数量,
            "n_rec":     实际返回数量,
            "n_test_pos": 测试集正样本数量
        }
    """
    n_rec = min(len(recommended_ids), top_n)
    n_test_pos = len(test_positive_ids)

    if n_rec == 0:
        return {
            "precision": 0.0,
            "recall": 0.0,
            "hit": 0,
            "hits": 0,
            "n_rec": 0,
            "n_test_pos": n_test_pos,
        }

    recommended_top = list(recommended_ids)[:n_rec]
    hits = len(set(recommended_top) & test_positive_ids)

    precision = hits / n_rec
    recall = hits / n_test_pos if n_test_pos > 0 else 0.0
    hit = 1 if hits > 0 else 0

    return {
        "precision": precision,
        "recall": recall,
        "hit": hit,
        "hits": hits,
        "n_rec": n_rec,
        "n_test_pos": n_test_pos,
    }


# ---------------------------------------------------------------------------
# 9. 单次评估流程
# ---------------------------------------------------------------------------
def evaluate_single_split(movies_df, ratings_df, user_ids, random_seed):
    """
    在给定随机种子的条件下完成一轮完整评估。

    流程：
      1. 对每个用户划分训练集 / 测试集
      2. 汇总所有训练集评分，构建推荐状态
      3. 对每个用户运行四种推荐算法
      4. 统计每对 (算法, 用户) 的指标

    Args:
        movies_df (pd.DataFrame): 全部上架电影
        ratings_df (pd.DataFrame): 全部评分
        user_ids (list[int]): 待评估用户 ID
        random_seed (int): 随机种子

    Returns:
        dict: {algorithm_key: {user_id: metrics_dict}}
    """
    # 步骤 1+2：划分并汇总训练集
    all_train_parts = []
    user_test_positives = {}  # user_id -> set of positive movie_ids in test

    for uid in user_ids:
        user_ratings = ratings_df[ratings_df["user_id"] == uid]
        if len(user_ratings) == 0:
            continue

        train_df, test_df = split_train_test(
            user_ratings, test_pos_count=TEST_POS_COUNT, random_seed=random_seed + uid
        )
        all_train_parts.append(train_df)

        # 测试集中 rating >= 7 的电影为"正样本"
        test_pos = test_df[test_df["rating"] >= POSITIVE_PREFERENCE_RATING]
        user_test_positives[uid] = set(test_pos["movie_id"].tolist())

    if not all_train_parts:
        return {}

    train_all = pd.concat(all_train_parts, ignore_index=True)

    # 步骤 3：构建推荐状态（仅用训练集）
    state = build_eval_state(movies_df, train_all)

    # 步骤 4：四种算法推荐函数映射
    recommend_funcs = {
        "content": recommend_content,
        "itemcf": recommend_itemcf,
        "svd": recommend_svd,
        "hybrid": recommend_hybrid,
    }

    # 步骤 5：逐用户、逐算法评估
    results = {}
    for algo_key, algo_func in recommend_funcs.items():
        results[algo_key] = {}
        for uid in user_ids:
            if uid not in user_test_positives:
                continue
            rec_ids = algo_func(uid, state, top_n=TOP_N)
            results[algo_key][uid] = compute_metrics(
                rec_ids, user_test_positives[uid], top_n=TOP_N
            )

    return results


# ---------------------------------------------------------------------------
# 10. 多次重复评估并汇总
# ---------------------------------------------------------------------------
def evaluate_multiple_splits(movies_df, ratings_df, user_ids,
                              n_repeats=N_REPEATS, base_seed=RANDOM_SEED_BASE):
    """
    多次随机划分取平均，输出均值 ± 标准差。

    Returns:
        summary (dict):
            {algorithm_key: {
                "precision_mean": float, "precision_std": float,
                "recall_mean": float,    "recall_std": float,
                "hit_rate_mean": float,  "hit_rate_std": float,
            }}
        all_details (list): 每次重复的完整结果（用于调试）
    """
    # 存储每个算法在每个 repeat 的用户平均指标
    algo_repeat_metrics = {
        algo: {"precision": [], "recall": [], "hit_rate": []}
        for algo in ["content", "itemcf", "svd", "hybrid"]
    }

    all_details = []

    for repeat in range(n_repeats):
        seed = base_seed + repeat * 100
        single_result = evaluate_single_split(
            movies_df, ratings_df, user_ids, random_seed=seed
        )
        all_details.append(single_result)

        for algo_key, user_metrics in single_result.items():
            if not user_metrics:
                continue
            precisions = [m["precision"] for m in user_metrics.values()]
            recalls = [m["recall"] for m in user_metrics.values()]
            hit_rates = [m["hit"] for m in user_metrics.values()]

            algo_repeat_metrics[algo_key]["precision"].append(np.mean(precisions))
            algo_repeat_metrics[algo_key]["recall"].append(np.mean(recalls))
            algo_repeat_metrics[algo_key]["hit_rate"].append(np.mean(hit_rates))

    # 汇总
    summary = {}
    for algo_key, metrics in algo_repeat_metrics.items():
        summary[algo_key] = {
            "precision_mean": float(np.mean(metrics["precision"])),
            "precision_std": float(np.std(metrics["precision"], ddof=1)),
            "recall_mean": float(np.mean(metrics["recall"])),
            "recall_std": float(np.std(metrics["recall"], ddof=1)),
            "hit_rate_mean": float(np.mean(metrics["hit_rate"])),
            "hit_rate_std": float(np.std(metrics["hit_rate"], ddof=1)),
        }

    return summary, all_details


# ---------------------------------------------------------------------------
# 11. 输出结果表格
# ---------------------------------------------------------------------------
def format_with_std(mean_val, std_val):
    """格式化 '均值 ± 标准差'"""
    return f"{mean_val:.4f} ± {std_val:.4f}"


def print_results(summary, algorithm_order):
    """
    打印整齐的评估结果表格。

    Args:
        summary (dict): evaluate_multiple_splits 返回的汇总字典
        algorithm_order (list): (显示名称, key) 的有序列表
    """
    print()
    print("=" * 85)
    print("                        离线推荐效果评估结果")
    print("=" * 85)
    print()
    print(f"  评估设置：")
    print(f"    - 评估用户数：{len(EVAL_USER_IDS)}")
    print(f"    - 随机划分次数：{N_REPEATS}")
    print(f"    - 每用户测试正样本：{TEST_POS_COUNT} 条（其余全入训练集）")
    print(f"    - 推荐列表长度：Top-{TOP_N}")
    print(f"    - 正样本阈值：rating >= {POSITIVE_PREFERENCE_RATING}")
    print()
    print("-" * 85)
    print(f"  {'算法':<22s} {'Precision@5':<22s} {'Recall@5':<22s} {'Hit Rate@5':<22s}")
    print("-" * 85)

    for display_name, algo_key in algorithm_order:
        if algo_key not in summary:
            continue
        s = summary[algo_key]
        p_str = format_with_std(s["precision_mean"], s["precision_std"])
        r_str = format_with_std(s["recall_mean"], s["recall_std"])
        h_str = format_with_std(s["hit_rate_mean"], s["hit_rate_std"])
        print(f"  {display_name:<22s} {p_str:<22s} {r_str:<22s} {h_str:<22s}")

    print("-" * 85)
    print()


def print_per_user_details(all_details, algorithm_order):
    """
    打印每个用户的详细命中情况（最后一次 repeat 的结果）。
    便于分析不同偏好用户在各算法下的表现差异。
    """
    if not all_details:
        return

    last_result = all_details[-1]

    print("=" * 100)
    print("                    各用户详细命中情况（最后一次划分）")
    print("=" * 100)
    print()

    for display_name, algo_key in algorithm_order:
        if algo_key not in last_result:
            continue
        print(f"  [{display_name}]")
        print(f"    {'用户':<8s} {'命中数':<8s} {'推荐数':<8s} {'测试正样本':<10s} "
              f"{'Precision':<12s} {'Recall':<12s} {'Hit':<6s}")
        print(f"    {'-' * 70}")

        user_metrics = last_result[algo_key]
        for uid in sorted(user_metrics.keys()):
            m = user_metrics[uid]
            # 根据 user_id 映射回用户标签
            user_label = chr(ord("A") + uid - 32) if 32 <= uid <= 41 else str(uid)
            print(f"    {user_label:<8s} {m['hits']:<8d} {m['n_rec']:<8d} "
                  f"{m['n_test_pos']:<10d} {m['precision']:<12.4f} "
                  f"{m['recall']:<12.4f} {m['hit']:<6d}")
        print()


# ---------------------------------------------------------------------------
# 12. 主入口
# ---------------------------------------------------------------------------
def main():
    """主评估流程：加载数据 → 多次随机划分评估 → 输出结果"""
    print("正在加载数据...")
    movies_df, ratings_df = load_all_data()

    # 筛选出待评估用户的评分
    eval_ratings = ratings_df[ratings_df["user_id"].isin(EVAL_USER_IDS)]
    if len(eval_ratings) == 0:
        print(f"错误：用户 {EVAL_USER_IDS} 没有任何评分记录，请先插入评分数据。")
        return

    user_count = eval_ratings["user_id"].nunique()
    print(f"待评估用户数：{user_count}")
    for uid in sorted(eval_ratings["user_id"].unique()):
        cnt = len(eval_ratings[eval_ratings["user_id"] == uid])
        pos_cnt = len(
            eval_ratings[
                (eval_ratings["user_id"] == uid)
                & (eval_ratings["rating"] >= POSITIVE_PREFERENCE_RATING)
            ]
        )
        label = chr(ord("A") + uid - 32) if 32 <= uid <= 41 else str(uid)
        print(f"  用户 {label} (id={uid}): {cnt} 条评分, 其中正样本 {pos_cnt} 条")

    # 算法显示顺序（与论文一致）
    algorithm_order = [
        ("内容推荐 (Content)", "content"),
        ("ItemCF", "itemcf"),
        ("SVD", "svd"),
        ("混合推荐 (Hybrid)", "hybrid"),
    ]

    print(f"\n开始评估（{N_REPEATS} 次随机划分）...")
    summary, all_details = evaluate_multiple_splits(
        movies_df, eval_ratings, EVAL_USER_IDS,
        n_repeats=N_REPEATS, base_seed=RANDOM_SEED_BASE,
    )

    # 输出汇总结果
    print_results(summary, algorithm_order)

    # 输出各用户详细结果
    print_per_user_details(all_details, algorithm_order)

    print("评估完成。")
    print()


if __name__ == "__main__":
    main()
