"""
svd_recommender.py - SVD推荐算法实现模块
"""
import pandas as pd
from surprise import Dataset, Reader, SVD
from surprise.model_selection import train_test_split

# =========================
# 1. 读取数据
# =========================
ratings = pd.read_csv("data/ml-latest-small/ratings.csv")
movies = pd.read_csv("data/ml-latest-small/movies.csv")

# =========================
# 2. 数据格式适配（surprise库要求）
# =========================
# 定义评分范围：MovieLens数据集评分是0.5-5分
reader = Reader(rating_scale=(0.5, 5.0))
# 加载数据：必须是[用户ID, 物品ID, 评分]三列顺序
data = Dataset.load_from_df(ratings[['userId', 'movieId', 'rating']], reader)

# 划分训练集和测试集，全量训练用full_trainset
trainset = data.build_full_trainset()

# =========================
# 3. 训练SVD模型
# =========================
# 可调整参数：n_factors(隐向量维度)、n_epochs(迭代次数)，默认值即可满足毕设需求
svd_model = SVD(n_factors=100, n_epochs=20, random_state=42)
svd_model.fit(trainset)

# =========================
# 4. SVD推荐函数
# =========================
def svd_recommend_movies(user_id, top_n=10):
    # 获取用户已评分的电影
    watched_movie_ids = ratings[ratings['userId'] == user_id]['movieId'].tolist()
    # 获取所有电影ID
    all_movie_ids = movies['movieId'].tolist()
    # 筛选出用户未评分的电影
    un_watched_movies = [mid for mid in all_movie_ids if mid not in watched_movie_ids]

    # 预测用户对未看电影的评分
    predict_scores = []
    for movie_id in un_watched_movies:
        # 预测评分：est就是预测的评分值
        pred = svd_model.predict(user_id, movie_id)
        predict_scores.append((movie_id, pred.est))

    # 按预测评分降序排序，取top_n
    predict_scores.sort(key=lambda x: x[1], reverse=True)
    top_movie_ids = [mid for mid, score in predict_scores[:top_n]]

    # 匹配电影名称
    recommended_movies = movies.set_index('movieId').loc[top_movie_ids]
    return recommended_movies[['title']]

# =========================
# 5. 测试SVD推荐
# =========================
if __name__ == "__main__":
    rec_svd = svd_recommend_movies(user_id=1, top_n=10)
    print("SVD算法推荐结果：")
    for i, title in enumerate(rec_svd['title'], 1):
        print(f"{i}. {title}")