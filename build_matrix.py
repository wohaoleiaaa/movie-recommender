"""
build_matrix.py 构建用户-电影评分矩阵 + ItemCF推荐
"""

import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

# =========================
# 1. 读取数据
# =========================
ratings = pd.read_csv("data/ml-latest-small/ratings.csv")
movies = pd.read_csv("data/ml-latest-small/movies.csv")

# =========================
# 2. 构建用户-电影评分矩阵
# =========================
user_movie_matrix = ratings.pivot_table(
    index='userId',
    columns='movieId',
    values='rating'
).fillna(0)

print("矩阵形状：", user_movie_matrix.shape)

# =========================
# 3. 计算电影相似度（ItemCF核心）
# =========================
item_similarity = cosine_similarity(user_movie_matrix.T)

print("相似度矩阵形状：", item_similarity.shape)

# =========================
# 4. 推荐函数
# =========================
def recommend_movies(user_id, top_n=10):
    user_ratings = user_movie_matrix.loc[user_id]
    watched_movies = user_ratings[user_ratings > 0]

    scores = np.zeros(item_similarity.shape[0])
    sim_sums = np.zeros(item_similarity.shape[0])  # 分母

    for movie_id, rating in watched_movies.items():
        movie_idx = user_movie_matrix.columns.get_loc(movie_id)

        similarities = item_similarity[movie_idx]

        scores += similarities * rating
        sim_sums += similarities

    # 避免除0
    sim_sums[sim_sums == 0] = 1

    scores = scores / sim_sums

    # 去掉已看电影
    for movie_id in watched_movies.index:
        movie_idx = user_movie_matrix.columns.get_loc(movie_id)
        scores[movie_idx] = 0

    top_indices = np.argsort(scores)[::-1][:top_n]
    recommended_movie_ids = user_movie_matrix.columns[top_indices]

    recommended_movies = movies.set_index('movieId').loc[recommended_movie_ids]

    return recommended_movies[['title']]

# =========================
# 5. 测试推荐
# =========================
rec_movies = recommend_movies(user_id=1, top_n=10)

print("\n推荐结果：")
for i, title in enumerate(rec_movies['title'], 1):
    print(f"{i}. {title}")