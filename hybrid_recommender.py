"""
hybrid_recommender.py - 混合推荐系统
"""
import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

# ==========================================
# 【初始化阶段】一次性加载所有数据和模型
# ==========================================
print("正在初始化混合推荐系统（加载数据+训练模型）...")

# --------------------------
# 1. 读取所有数据
# --------------------------
ratings = pd.read_csv("data/ml-latest-small/ratings.csv")
movies = pd.read_csv("data/ml-latest-small/movies.csv")
tags = pd.read_csv("data/ml-latest-small/tags.csv")

# --------------------------
# 2. 初始化 ItemCF 模型
# --------------------------
print("正在加载 ItemCF ...")
user_movie_matrix = ratings.pivot_table(
    index='userId', columns='movieId', values='rating'
).fillna(0)
item_sim_matrix = cosine_similarity(user_movie_matrix.T)
# 构建ID到索引的映射
item_movie_id_to_idx = {mid: idx for idx, mid in enumerate(user_movie_matrix.columns)}
item_idx_to_movie_id = {idx: mid for idx, mid in enumerate(user_movie_matrix.columns)}

# --------------------------
# 3. 初始化 SVD 模型
# --------------------------
print("正在加载 SVD ...")
n_components = 100
svd = TruncatedSVD(n_components=n_components, random_state=42)
user_features = svd.fit_transform(user_movie_matrix)
movie_features = svd.components_.T
predicted_ratings_matrix = np.dot(user_features, movie_features.T)
svd_pred_df = pd.DataFrame(
    predicted_ratings_matrix,
    index=user_movie_matrix.index,
    columns=user_movie_matrix.columns
)

# --------------------------
# 4. 初始化 基于内容的 模型
# --------------------------
print("正在加载 基于内容的推荐 ...")
# 处理内容特征
movie_tags_merged = tags.groupby('movieId')['tag'].apply(lambda x: ' '.join(x)).reset_index()
movies_with_tags = pd.merge(movies, movie_tags_merged, on='movieId', how='left')
movies_with_tags['tag'] = movies_with_tags['tag'].fillna('')
movies_with_tags['content'] = movies_with_tags['genres'].str.replace('|', ' ') + ' ' + movies_with_tags['tag']
# TF-IDF
tfidf = TfidfVectorizer(stop_words='english')
tfidf_matrix = tfidf.fit_transform(movies_with_tags['content'])
content_sim_matrix = cosine_similarity(tfidf_matrix, tfidf_matrix)
content_movie_id_to_idx = pd.Series(movies_with_tags.index, index=movies_with_tags['movieId']).to_dict()

print("✅ 初始化完成！")


# ==========================================
# 【算法阶段】三个单算法的得分计算函数
# ==========================================

def get_itemcf_score(user_id):
    """获取 ItemCF 算法对该用户所有电影的推荐得分（归一化到0-1）"""
    user_ratings = user_movie_matrix.loc[user_id]
    watched = user_ratings[user_ratings > 0]

    scores = np.zeros(item_sim_matrix.shape[0])
    sim_sums = np.zeros(item_sim_matrix.shape[0])

    for mid, rating in watched.items():
        if mid not in item_movie_id_to_idx: continue
        idx = item_movie_id_to_idx[mid]
        scores += item_sim_matrix[idx] * rating
        sim_sums += item_sim_matrix[idx]

    sim_sums[sim_sums == 0] = 1
    scores = scores / sim_sums

    # 归一化
    score_series = pd.Series(scores, index=user_movie_matrix.columns)
    score_series = (score_series - score_series.min()) / (score_series.max() - score_series.min() + 1e-8)
    return score_series


def get_svd_score(user_id):
    """获取 SVD 算法对该用户所有电影的推荐得分（归一化到0-1）"""
    score_series = svd_pred_df.loc[user_id].copy()
    # 归一化
    score_series = (score_series - score_series.min()) / (score_series.max() - score_series.min() + 1e-8)
    return score_series


def get_content_score(user_id):
    """获取 基于内容 算法对该用户所有电影的推荐得分（归一化到0-1）"""
    user_ratings = ratings[ratings['userId'] == user_id]
    user_likes = user_ratings[user_ratings['rating'] >= 4.0]

    scores = np.zeros(len(movies_with_tags))

    if len(user_likes) > 0:
        for _, row in user_likes.iterrows():
            mid = row['movieId']
            rating = row['rating']
            if mid not in content_movie_id_to_idx: continue
            idx = content_movie_id_to_idx[mid]
            scores += content_sim_matrix[idx] * rating

    score_series = pd.Series(scores, index=movies_with_tags['movieId'])
    # 归一化
    if score_series.max() > 0:
        score_series = (score_series - score_series.min()) / (score_series.max() - score_series.min() + 1e-8)
    return score_series


# ==========================================
# 【核心阶段】混合推荐主函数
# ==========================================

def hybrid_recommend(user_id, top_n=10):
    """
    混合推荐核心逻辑
    策略：
    1. 新用户（评分<5条）：内容推荐权重最高（解决冷启动）
    2. 老用户：协同过滤+SVD权重最高（保证精准度）
    """
    # 1. 判断用户是否为新用户
    user_rating_count = len(ratings[ratings['userId'] == user_id])

    # 2. 设置权重（这是你的毕设核心参数，可以调整优化）
    if user_rating_count < 5:
        print(f"👉 用户 {user_id} 是新用户（仅{user_rating_count}条评分），启动冷启动模式（内容优先）")
        w_itemcf = 0.1
        w_svd = 0.1
        w_content = 0.8
    else:
        print(f"👉 用户 {user_id} 是老用户（{user_rating_count}条评分），启动精准推荐模式（协同过滤优先）")
        w_itemcf = 0.4
        w_svd = 0.4
        w_content = 0.2

    # 3. 获取三个算法的得分
    s_itemcf = get_itemcf_score(user_id)
    s_svd = get_svd_score(user_id)
    s_content = get_content_score(user_id)

    # 4. 加权融合
    final_scores = pd.Series(0.0, index=movies['movieId'])

    for mid in movies['movieId']:
        score = 0.0
        if mid in s_itemcf.index: score += s_itemcf[mid] * w_itemcf
        if mid in s_svd.index: score += s_svd[mid] * w_svd
        if mid in s_content.index: score += s_content[mid] * w_content
        final_scores[mid] = score

    # 5. 去掉已看电影，取Top N
    watched_mids = ratings[ratings['userId'] == user_id]['movieId'].tolist()
    final_scores = final_scores.drop(watched_mids)

    top_mids = final_scores.sort_values(ascending=False).head(top_n).index
    result = movies.set_index('movieId').loc[top_mids][['title', 'genres']]

    return result, final_scores


# ==========================================
# 【测试阶段】运行看看效果！
# ==========================================

if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("测试1：老用户（用户1，有很多评分）")
    print("=" * 50)
    rec_old, _ = hybrid_recommend(user_id=1, top_n=10)
    print("\n🎬 混合推荐结果：")
    for i, row in enumerate(rec_old.itertuples(), 1):
        print(f"{i}. {row.title}")

    print("\n" + "=" * 50)
    print("测试2：新用户（找一个评分很少的用户，比如用户53）")
    print("=" * 50)
    # 先看看用户53有多少条评分
    print(f"用户53的评分数：{len(ratings[ratings['userId'] == 53])}")
    rec_new, _ = hybrid_recommend(user_id=53, top_n=10)
    print("\n🎬 混合推荐结果（冷启动）：")
    for i, row in enumerate(rec_new.itertuples(), 1):
        print(f"{i}. {row.title}")