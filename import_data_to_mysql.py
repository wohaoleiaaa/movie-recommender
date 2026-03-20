"""
import_data_to_mysql.py 导入数据到MySQL
"""
import pandas as pd
from sqlalchemy import create_engine

# =========================
# 数据库连接配置（只改密码！其他都不用动）
# =========================
host = 'localhost'
port = 3306
user = 'root'
password = '123456'  # 👈 只改这里！换成你自己的MySQL密码
database = 'movie_recommender_db'  # 你的数据库名，完全匹配

# 创建数据库连接引擎
engine = create_engine(f'mysql+pymysql://{user}:{password}@{host}:{port}/{database}?charset=utf8mb4')

# =========================
# 1. 读取并处理电影数据（适配你的movie表）
# =========================
print("正在处理电影数据...")
movies = pd.read_csv("data/ml-latest-small/movies.csv")
# 提取上映年份，适配你表里的release_date字段
movies['release_year'] = movies['title'].str.extract(r'\((\d{4})\)')
# 整理成和你的表完全匹配的字段
movie_table = pd.DataFrame({
    'movie_id': movies['movieId'],
    'title': movies['title'],
    'genres': movies['genres'],
    'release_date': movies['release_year']
})

# =========================
# 2. 读取并处理评分数据（适配你的user_rating表）
# =========================
print("正在处理评分数据...")
ratings = pd.read_csv("data/ml-latest-small/ratings.csv")
# 整理成和你的表完全匹配的字段
rating_table = pd.DataFrame({
    'user_id': ratings['userId'],
    'movie_id': ratings['movieId'],
    'rating': ratings['rating']
})

# =========================
# 3. 导入数据库
# =========================
print("正在导入电影表数据...")
# if_exists='append'：追加数据，不会清空你的表结构
movie_table.to_sql('movie', engine, if_exists='append', index=False)

print("正在导入评分表数据（数据量较大，可能需要5-10秒，请耐心等待）...")
# chunksize=1000：分批导入，避免内存溢出
rating_table.to_sql('user_rating', engine, if_exists='append', index=False, chunksize=1000)

# =========================
# 4. 插入测试用户（方便后续测试登录）
# =========================
print("正在插入测试用户...")
test_user = pd.DataFrame({
    'username': ['test'],
    'password': ['123456'],
    'nickname': ['测试用户']
})
test_user.to_sql('user', engine, if_exists='append', index=False)

print("✅ 所有数据导入完成！")