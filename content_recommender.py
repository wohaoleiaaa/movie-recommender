"""
content_recommender.py
"""
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# =========================
# 1. 读取数据
# =========================
print("正在读取数据...")
movies = pd.read_csv("data/ml-latest-small/movies.csv")
ratings = pd.read_csv("data/ml-latest-small/ratings.csv")
tags = pd.read_csv("data/ml-latest-small/tags.csv")

# =========================
# 2. 构建电影的「内容特征」
# =========================
print("正在构建电影内容特征...")

# 2.1 处理标签数据：把同一部电影的所有标签合并成一段文本
movie_tags_merged = tags.groupby('movieId')['tag'].apply(lambda x: ' '.join(x)).reset_index()

# 2.2 合并电影信息和标签
movies_with_tags = pd.merge(movies, movie_tags_merged, on='movieId', how='left')

# 2.3 填充空值：如果电影没有标签，就留空
movies_with_tags['tag'] = movies_with_tags['tag'].fillna('')

# 2.4 生成最终的「内容特征文本」：把电影类型（把|换成空格）和标签拼在一起
# 例如："Adventure Animation Children Comedy Comedy funny"
movies_with_tags['content'] = movies_with_tags['genres'].str.replace('|', ' ') + ' ' + movies_with_tags['tag']

# =========================
# 3. 用 TF-IDF 算法把文本转换成数学向量
# =========================
print("正在计算内容相似度矩阵（这步可能需要几秒钟）...")

# 初始化 TF-IDF 模型，自动去除 "the", "a" 这类没用的英文停用词
tfidf = TfidfVectorizer(stop_words='english')

# 把内容文本转换成 TF-IDF 矩阵
tfidf_matrix = tfidf.fit_transform(movies_with_tags['content'])

# 计算电影和电影之间的余弦相似度矩阵
# 这是一个 9742 x 9742 的矩阵（因为有9742部电影），每个值代表两部电影的相似程度
content_sim_matrix = cosine_similarity(tfidf_matrix, tfidf_matrix)

# 构建一个辅助映射：方便通过 movieId 快速找到它在矩阵里的索引
movie_id_to_idx = pd.Series(movies_with_tags.index, index=movies_with_tags['movieId']).to_dict()


# =========================
# 4. 基于内容的推荐函数
# =========================
def content_recommend(user_id, top_n=10):
    print(f"正在为用户 {user_id} 生成基于内容的推荐...")

    # 第一步：找到这个用户喜欢的电影
    # 我们定义：评分 >= 4.0 分算喜欢
    user_ratings = ratings[ratings['userId'] == user_id]
    user_likes = user_ratings[user_ratings['rating'] >= 4.0]

    # 如果用户是新用户，根本没有评分数据（冷启动），我们直接返回最热门的电影
    if len(user_likes) == 0:
        print("该用户评分数据太少，返回热门电影作为冷启动推荐。")
        # 统计每部电影的评分人数，取最多的前10部
        hot_movie_ids = ratings.groupby('movieId').size().sort_values(ascending=False).head(top_n).index
        return movies[movies['movieId'].isin(hot_movie_ids)][['title', 'genres']]

    # 第二步：根据用户喜欢的电影，计算推荐得分
    # 初始化一个全0的得分数组
    total_scores = np.zeros(len(movies_with_tags))

    # 遍历用户喜欢的每一部电影
    for _, row in user_likes.iterrows():
        movie_id = row['movieId']
        user_rating = row['rating']

        # 找到这部电影在相似度矩阵中的索引
        if movie_id not in movie_id_to_idx:
            continue
        movie_idx = movie_id_to_idx[movie_id]

        # 核心逻辑：
        # 把这部电影和其他所有电影的相似度，乘以用户给它的评分，累加到总得分里
        # 用户给这部电影的评分越高，它的权重就越大
        total_scores += content_sim_matrix[movie_idx] * user_rating

    # 第三步：筛选出推荐结果
    # 把得分转成 Series，方便处理
    score_series = pd.Series(total_scores, index=movies_with_tags['movieId'])

    # 去掉用户已经看过的电影
    watched_movie_ids = user_ratings['movieId'].tolist()
    score_series = score_series.drop(watched_movie_ids)

    # 按得分从高到低排序，取前 top_n 个
    top_movie_ids = score_series.sort_values(ascending=False).head(top_n).index

    # 返回推荐结果
    return movies[movies['movieId'].isin(top_movie_ids)][['title', 'genres']]


# =========================
# 5. 测试一下！
# =========================
if __name__ == "__main__":
    # 还是用用户1来测试，方便和刚才的SVD结果对比
    rec_content = content_recommend(user_id=1, top_n=10)

    print("\n===== 基于内容的推荐结果 =====")
    for i, row in enumerate(rec_content.itertuples(), 1):
        print(f"{i}. {row.title} | 类型：{row.genres}")