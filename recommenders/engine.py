"""供各推荐接口共享的推荐引擎状态。"""

from threading import RLock

import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from db import get_sqlalchemy_engine


movies = pd.DataFrame(columns=["movie_id", "title", "genres"])
ratings = pd.DataFrame(columns=["user_id", "movie_id", "rating"])
tags = pd.DataFrame(columns=["user_id", "movie_id", "tag"])

user_movie_matrix = pd.DataFrame()
item_sim_matrix = np.array([])
item_movie_id_to_idx = {}

svd = None
svd_pred_df = pd.DataFrame()

content_sim_matrix = np.array([])
content_movie_id_to_idx = {}

_state_lock = RLock()


def _load_movies(sql_engine):
    """仅加载当前可展示的电影，避免下架电影继续参与推荐。"""
    return pd.read_sql(
        """
        SELECT movie_id, title, genres
        FROM movie
        WHERE status = 1
        """,
        sql_engine,
    )


def _load_ratings(sql_engine):
    return pd.read_sql("SELECT user_id, movie_id, rating FROM user_rating", sql_engine)


def _load_tags(sql_engine):
    has_tags = pd.read_sql("SHOW TABLES LIKE 'movie_tag'", sql_engine).shape[0] > 0
    if has_tags:
        return pd.read_sql("SELECT user_id, movie_id, tag FROM movie_tag", sql_engine)
    return pd.DataFrame(columns=["user_id", "movie_id", "tag"])


def _build_rating_models(ratings_df):
    """根据评分数据构建协同过滤和矩阵分解所需结构。"""
    rating_state = {
        "svd": None,
        "svd_pred_df": pd.DataFrame(),
        "user_movie_matrix": pd.DataFrame(),
        "item_sim_matrix": np.array([]),
        "item_movie_id_to_idx": {},
    }

    if len(ratings_df) == 0:
        return rating_state

    user_movie_matrix_df = ratings_df.pivot_table(
        index="user_id", columns="movie_id", values="rating"
    ).fillna(0)
    item_sim_matrix_arr = cosine_similarity(user_movie_matrix_df.T)
    item_movie_id_to_idx_map = {
        movie_id: idx for idx, movie_id in enumerate(user_movie_matrix_df.columns)
    }

    rating_state.update(
        {
            "user_movie_matrix": user_movie_matrix_df,
            "item_sim_matrix": item_sim_matrix_arr,
            "item_movie_id_to_idx": item_movie_id_to_idx_map,
        }
    )

    if user_movie_matrix_df.shape[1] == 0:
        return rating_state

    n_components = min(
        100,
        user_movie_matrix_df.shape[1] - 1,
        user_movie_matrix_df.shape[0] - 1,
    )
    if n_components <= 0:
        return rating_state

    svd_model = TruncatedSVD(n_components=n_components, random_state=42)
    user_features = svd_model.fit_transform(user_movie_matrix_df)
    movie_features = svd_model.components_.T
    svd_pred_df_local = pd.DataFrame(
        np.dot(user_features, movie_features.T),
        index=user_movie_matrix_df.index,
        columns=user_movie_matrix_df.columns,
    )

    rating_state.update(
        {
            "svd": svd_model,
            "svd_pred_df": svd_pred_df_local,
        }
    )
    return rating_state


def _build_content_model(movies_df):
    """根据电影类型字段构建内容相似度矩阵。"""
    if len(movies_df) == 0:
        return {
            "movies": movies_df,
            "content_sim_matrix": np.array([]),
            "content_movie_id_to_idx": {},
        }

    movies_df = movies_df.copy()
    movies_df["content"] = movies_df["genres"].fillna("").str.replace("|", " ", regex=False)
    tfidf = TfidfVectorizer(stop_words="english")
    tfidf_matrix = tfidf.fit_transform(movies_df["content"])

    return {
        "movies": movies_df,
        "content_sim_matrix": cosine_similarity(tfidf_matrix, tfidf_matrix),
        "content_movie_id_to_idx": pd.Series(movies_df.index, index=movies_df["movie_id"]).to_dict(),
    }


def _build_state(movies_df, ratings_df, tags_df):
    state = {
        "movies": movies_df,
        "ratings": ratings_df,
        "tags": tags_df,
    }
    state.update(_build_rating_models(ratings_df))
    state.update(_build_content_model(movies_df))
    return state


def _apply_state(state):
    global movies, ratings, tags
    global user_movie_matrix, item_sim_matrix, item_movie_id_to_idx
    global svd, svd_pred_df, content_sim_matrix, content_movie_id_to_idx

    with _state_lock:
        movies = state["movies"]
        ratings = state["ratings"]
        tags = state["tags"]
        user_movie_matrix = state["user_movie_matrix"]
        item_sim_matrix = state["item_sim_matrix"]
        item_movie_id_to_idx = state["item_movie_id_to_idx"]
        svd = state["svd"]
        svd_pred_df = state["svd_pred_df"]
        content_sim_matrix = state["content_sim_matrix"]
        content_movie_id_to_idx = state["content_movie_id_to_idx"]


def _load_full_state():
    sql_engine = get_sqlalchemy_engine()
    movies_df = _load_movies(sql_engine)
    ratings_df = _load_ratings(sql_engine)
    tags_df = _load_tags(sql_engine)
    return _build_state(movies_df, ratings_df, tags_df)


def _load_rating_only_state():
    sql_engine = get_sqlalchemy_engine()
    ratings_df = _load_ratings(sql_engine)
    with _state_lock:
        current_movies = movies
        current_tags = tags
        current_content_sim_matrix = content_sim_matrix
        current_content_movie_id_to_idx = content_movie_id_to_idx

    state = {
        "movies": current_movies,
        "ratings": ratings_df,
        "tags": current_tags,
        "content_sim_matrix": current_content_sim_matrix,
        "content_movie_id_to_idx": current_content_movie_id_to_idx,
    }
    state.update(_build_rating_models(ratings_df))
    return state


def get_state():
    """返回当前推荐状态快照，供接口层在一次请求内稳定读取。"""
    with _state_lock:
        return {
            "movies": movies,
            "ratings": ratings,
            "tags": tags,
            "user_movie_matrix": user_movie_matrix,
            "item_sim_matrix": item_sim_matrix,
            "item_movie_id_to_idx": item_movie_id_to_idx,
            "svd": svd,
            "svd_pred_df": svd_pred_df,
            "content_sim_matrix": content_sim_matrix,
            "content_movie_id_to_idx": content_movie_id_to_idx,
        }


def initialize_recommender():
    """启动时加载数据库数据，并初始化全部推荐结构。"""
    print("正在初始化推荐模型...")
    state = _load_full_state()
    _apply_state(state)
    print("推荐模型初始化完成。")


def refresh_all():
    """电影或评分数据变更后，重建完整推荐状态。"""
    print("正在全量刷新推荐模型数据...")
    try:
        state = _load_full_state()
        _apply_state(state)
        print("推荐模型全量刷新完成。")
        return True
    except Exception as exc:
        print(f"全量刷新推荐模型失败: {str(exc)}")
        return False


def hybrid_recommend(user_id, top_n=10, state=None):
    """按原有权重融合协同过滤、矩阵分解和内容推荐得分。"""
    state = state or get_state()
    movies_df = state["movies"]
    ratings_df = state["ratings"]
    user_movie_matrix_df = state["user_movie_matrix"]
    item_sim_matrix_arr = state["item_sim_matrix"]
    item_movie_id_to_idx_map = state["item_movie_id_to_idx"]
    svd_pred_df_local = state["svd_pred_df"]
    content_sim_matrix_arr = state["content_sim_matrix"]
    content_movie_id_to_idx_map = state["content_movie_id_to_idx"]

    if len(movies_df) == 0:
        return []

    user_rating_count = len(ratings_df[ratings_df["user_id"] == user_id])

    if user_rating_count < 5:
        w_itemcf = 0.1
        w_svd = 0.1
        w_content = 0.8
    else:
        w_itemcf = 0.4
        w_svd = 0.4
        w_content = 0.2

    s_itemcf = pd.Series(0.0, index=movies_df["movie_id"])
    if user_id in user_movie_matrix_df.index and len(item_sim_matrix_arr) > 0:
        user_ratings = user_movie_matrix_df.loc[user_id]
        watched = user_ratings[user_ratings > 0]
        scores = np.zeros(item_sim_matrix_arr.shape[0])
        sim_sums = np.zeros(item_sim_matrix_arr.shape[0])
        for movie_id, rating in watched.items():
            if movie_id in item_movie_id_to_idx_map:
                idx = item_movie_id_to_idx_map[movie_id]
                scores += item_sim_matrix_arr[idx] * rating
                sim_sums += item_sim_matrix_arr[idx]
        sim_sums[sim_sums == 0] = 1
        scores = scores / sim_sums
        s_itemcf = pd.Series(scores, index=user_movie_matrix_df.columns)
        if s_itemcf.max() > s_itemcf.min():
            s_itemcf = (s_itemcf - s_itemcf.min()) / (
                s_itemcf.max() - s_itemcf.min() + 1e-8
            )

    s_svd = pd.Series(0.0, index=movies_df["movie_id"])
    if user_id in svd_pred_df_local.index:
        s_svd = svd_pred_df_local.loc[user_id]
        if s_svd.max() > s_svd.min():
            s_svd = (s_svd - s_svd.min()) / (s_svd.max() - s_svd.min() + 1e-8)

    s_content = pd.Series(0.0, index=movies_df["movie_id"])
    user_likes = ratings_df[(ratings_df["user_id"] == user_id) & (ratings_df["rating"] >= 4.0)]
    if len(user_likes) > 0 and len(content_sim_matrix_arr) > 0:
        scores = np.zeros(len(movies_df))
        for _, row in user_likes.iterrows():
            movie_id = row["movie_id"]
            rating = row["rating"]
            if movie_id in content_movie_id_to_idx_map:
                idx = content_movie_id_to_idx_map[movie_id]
                scores += content_sim_matrix_arr[idx] * rating
        s_content = pd.Series(scores, index=movies_df["movie_id"])
        if s_content.max() > 0:
            s_content = (s_content - s_content.min()) / (
                s_content.max() - s_content.min() + 1e-8
            )

    final_scores = pd.Series(0.0, index=movies_df["movie_id"])
    for movie_id in movies_df["movie_id"]:
        score = 0.0
        if movie_id in s_itemcf.index:
            score += s_itemcf[movie_id] * w_itemcf
        if movie_id in s_svd.index:
            score += s_svd[movie_id] * w_svd
        if movie_id in s_content.index:
            score += s_content[movie_id] * w_content
        final_scores[movie_id] = score

    watched_movie_ids = ratings_df[ratings_df["user_id"] == user_id]["movie_id"].tolist()
    final_scores = final_scores.drop(watched_movie_ids, errors="ignore")
    return final_scores.sort_values(ascending=False).head(top_n).index.tolist()


def refresh_ratings():
    """评分变更后重新加载评分数据并重建依赖模型。"""
    print("正在刷新评分相关推荐模型数据...")
    try:
        state = _load_rating_only_state()
        _apply_state(state)
        print("评分相关推荐模型刷新完成。")
        return True
    except Exception as exc:
        print(f"刷新评分相关推荐模型失败: {str(exc)}")
        return False
