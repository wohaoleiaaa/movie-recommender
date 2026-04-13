"""供各推荐接口共享的推荐引擎状态。

这个模块的目标不是重写推荐逻辑，
而是把原来放在主入口文件里的模型初始化、刷新和混合推荐逻辑
独立出来，方便后续维护。
"""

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


def _load_base_data():
    """加载推荐系统依赖的电影、评分和标签基础数据。"""
    global movies, ratings, tags

    sql_engine = get_sqlalchemy_engine()
    movies = pd.read_sql("SELECT movie_id, title, genres FROM movie", sql_engine)
    ratings = pd.read_sql("SELECT user_id, movie_id, rating FROM user_rating", sql_engine)
    has_tags = pd.read_sql("SHOW TABLES LIKE 'movie_tag'", sql_engine).shape[0] > 0
    if has_tags:
        tags = pd.read_sql("SELECT user_id, movie_id, tag FROM movie_tag", sql_engine)
    else:
        tags = pd.DataFrame(columns=["user_id", "movie_id", "tag"])


def _build_rating_models():
    """根据最新评分数据构建协同过滤和矩阵分解所需结构。"""
    global svd, svd_pred_df, user_movie_matrix, item_sim_matrix, item_movie_id_to_idx

    svd = None

    if len(ratings) > 0:
        user_movie_matrix = ratings.pivot_table(
            index="user_id", columns="movie_id", values="rating"
        ).fillna(0)
        item_sim_matrix = cosine_similarity(user_movie_matrix.T)
        item_movie_id_to_idx = {
            movie_id: idx for idx, movie_id in enumerate(user_movie_matrix.columns)
        }
    else:
        user_movie_matrix = pd.DataFrame()
        item_sim_matrix = np.array([])
        item_movie_id_to_idx = {}

    if len(ratings) > 0 and user_movie_matrix.shape[1] > 0:
        n_components = min(
            100,
            user_movie_matrix.shape[1] - 1,
            user_movie_matrix.shape[0] - 1,
        )
        if n_components > 0:
            svd = TruncatedSVD(n_components=n_components, random_state=42)
            user_features = svd.fit_transform(user_movie_matrix)
            movie_features = svd.components_.T
            svd_pred_df = pd.DataFrame(
                np.dot(user_features, movie_features.T),
                index=user_movie_matrix.index,
                columns=user_movie_matrix.columns,
            )
            return

    svd_pred_df = pd.DataFrame()


def _build_content_model():
    """根据电影类型字段构建内容相似度矩阵。"""
    global content_sim_matrix, content_movie_id_to_idx, movies

    if len(movies) > 0:
        movies = movies.copy()
        movies["content"] = movies["genres"].fillna("").str.replace("|", " ", regex=False)
        tfidf = TfidfVectorizer(stop_words="english")
        tfidf_matrix = tfidf.fit_transform(movies["content"])
        content_sim_matrix = cosine_similarity(tfidf_matrix, tfidf_matrix)
        content_movie_id_to_idx = pd.Series(movies.index, index=movies["movie_id"]).to_dict()
    else:
        content_sim_matrix = np.array([])
        content_movie_id_to_idx = {}


def initialize_recommender():
    """启动时加载数据库数据，并初始化全部推荐结构。"""
    print("正在初始化推荐模型...")
    _load_base_data()
    _build_rating_models()
    _build_content_model()
    print("推荐模型初始化完成。")


def hybrid_recommend(user_id, top_n=10):
    """按原有权重融合协同过滤、矩阵分解和内容推荐得分。"""
    user_rating_count = len(ratings[ratings["user_id"] == user_id])

    if user_rating_count < 5:
        w_itemcf = 0.1
        w_svd = 0.1
        w_content = 0.8
    else:
        w_itemcf = 0.4
        w_svd = 0.4
        w_content = 0.2

    s_itemcf = pd.Series(0.0, index=movies["movie_id"])
    if user_id in user_movie_matrix.index and len(item_sim_matrix) > 0:
        user_ratings = user_movie_matrix.loc[user_id]
        watched = user_ratings[user_ratings > 0]
        scores = np.zeros(item_sim_matrix.shape[0])
        sim_sums = np.zeros(item_sim_matrix.shape[0])
        for movie_id, rating in watched.items():
            if movie_id in item_movie_id_to_idx:
                idx = item_movie_id_to_idx[movie_id]
                scores += item_sim_matrix[idx] * rating
                sim_sums += item_sim_matrix[idx]
        sim_sums[sim_sums == 0] = 1
        scores = scores / sim_sums
        s_itemcf = pd.Series(scores, index=user_movie_matrix.columns)
        if s_itemcf.max() > s_itemcf.min():
            s_itemcf = (s_itemcf - s_itemcf.min()) / (
                s_itemcf.max() - s_itemcf.min() + 1e-8
            )

    s_svd = pd.Series(0.0, index=movies["movie_id"])
    if user_id in svd_pred_df.index:
        s_svd = svd_pred_df.loc[user_id]
        if s_svd.max() > s_svd.min():
            s_svd = (s_svd - s_svd.min()) / (s_svd.max() - s_svd.min() + 1e-8)

    s_content = pd.Series(0.0, index=movies["movie_id"])
    user_likes = ratings[(ratings["user_id"] == user_id) & (ratings["rating"] >= 4.0)]
    if len(user_likes) > 0 and len(content_sim_matrix) > 0:
        scores = np.zeros(len(movies))
        for _, row in user_likes.iterrows():
            movie_id = row["movie_id"]
            rating = row["rating"]
            if movie_id in content_movie_id_to_idx:
                idx = content_movie_id_to_idx[movie_id]
                scores += content_sim_matrix[idx] * rating
        s_content = pd.Series(scores, index=movies["movie_id"])
        if s_content.max() > 0:
            s_content = (s_content - s_content.min()) / (
                s_content.max() - s_content.min() + 1e-8
            )

    final_scores = pd.Series(0.0, index=movies["movie_id"])
    for movie_id in movies["movie_id"]:
        score = 0.0
        if movie_id in s_itemcf.index:
            score += s_itemcf[movie_id] * w_itemcf
        if movie_id in s_svd.index:
            score += s_svd[movie_id] * w_svd
        if movie_id in s_content.index:
            score += s_content[movie_id] * w_content
        final_scores[movie_id] = score

    watched_movie_ids = ratings[ratings["user_id"] == user_id]["movie_id"].tolist()
    final_scores = final_scores.drop(watched_movie_ids, errors="ignore")
    return final_scores.sort_values(ascending=False).head(top_n).index.tolist()


def refresh_ratings():
    """评分变更后重新加载评分数据并重建依赖模型。"""
    global ratings

    print("正在刷新推荐模型数据...")
    sql_engine = get_sqlalchemy_engine()
    try:
        ratings = pd.read_sql("SELECT user_id, movie_id, rating FROM user_rating", sql_engine)
        _build_rating_models()
        print("推荐模型数据刷新完成。")
    except Exception as exc:
        print(f"刷新推荐模型失败: {str(exc)}")
