"""
import_data_to_mysql.py - 导入MovieLens数据到MySQL
支持增强的电影表结构（导演、演员、简介等字段）
"""
import pandas as pd
from sqlalchemy import create_engine
import random

# =========================
# 数据库连接配置
# =========================
host = 'localhost'
port = 3306
user = 'root'
password = '123456'  # 请修改为你的MySQL密码
database = 'movie_recommender_db2'

engine = create_engine(f'mysql+pymysql://{user}:{password}@{host}:{port}/{database}?charset=utf8mb4')

# =========================
# 模拟数据生成（用于演示）
# =========================
DIRECTORS = [
    'Christopher Nolan', 'Steven Spielberg', 'Martin Scorsese', 'Quentin Tarantino',
    'James Cameron', 'David Fincher', 'Ridley Scott', 'Denis Villeneuve',
    'Peter Jackson', 'Coen Brothers', 'Tim Burton', 'Wes Anderson',
    '张艺谋', '李安', '王家卫', '陈凯歌', '姜文', '冯小刚'
]

ACTORS = [
    'Leonardo DiCaprio', 'Tom Hanks', 'Brad Pitt', 'Morgan Freeman',
    'Robert De Niro', 'Al Pacino', 'Christian Bale', 'Matt Damon',
    'Scarlett Johansson', 'Natalie Portman', 'Jennifer Lawrence', 'Emma Stone',
    'Denzel Washington', 'Samuel L. Jackson', 'Will Smith', 'Johnny Depp',
    '刘德华', '梁朝伟', '周星驰', '成龙', '章子怡', '巩俐', '周迅', '葛优'
]

DESCRIPTIONS = [
    "一部扣人心弦的电影，讲述了主人公在逆境中成长的故事。剧情跌宕起伏，人物刻画深入人心。",
    "这是一部经典之作，融合了动作、悬疑与情感元素，带给观众全新的观影体验。",
    "影片以独特的视角展现了人性的复杂与美好，是一部值得反复品味的佳作。",
    "导演用细腻的镜头语言讲述了一个关于爱、勇气与希望的故事，令人动容。",
    "电影节奏紧凑，特效震撼，是一部不可多得的视觉盛宴。",
    "本片探讨了深刻的社会议题，同时不失娱乐性，是一部思想与商业兼具的佳作。",
]

def generate_mock_data():
    """生成模拟的导演、演员、简介数据"""
    director = random.choice(DIRECTORS)
    actors = '|'.join(random.sample(ACTORS, random.randint(2, 5)))
    description = random.choice(DESCRIPTIONS)
    return director, actors, description

# =========================
# 1. 读取并处理电影数据
# =========================
print("正在处理电影数据...")
movies = pd.read_csv("data/ml-latest-small/movies.csv")

# 提取上映年份
movies['release_year'] = movies['title'].str.extract(r'\((\d{4})\)')

# 生成模拟数据
directors = []
actors_list = []
descriptions = []
for _ in range(len(movies)):
    d, a, desc = generate_mock_data()
    directors.append(d)
    actors_list.append(a)
    descriptions.append(desc)

# 整理成目标表结构
movie_table = pd.DataFrame({
    'movie_id': movies['movieId'],
    'title': movies['title'],
    'genres': movies['genres'],
    'release_date': movies['release_year'],
    'director': directors,
    'actors': actors_list,
    'description': descriptions,
    'poster_url': None,  # 暂无海报
    'avg_rating': 0.0,
    'rating_count': 0,
    'view_count': 0,
    'favorite_count': 0,
    'status': 1
})

# =========================
# 2. 读取并处理评分数据
# =========================
print("正在处理评分数据...")
ratings = pd.read_csv("data/ml-latest-small/ratings.csv")

rating_table = pd.DataFrame({
    'user_id': ratings['userId'],
    'movie_id': ratings['movieId'],
    'rating': ratings['rating']
})

# =========================
# 3. 读取并处理标签数据
# =========================
print("正在处理标签数据...")
tags = pd.read_csv("data/ml-latest-small/tags.csv")

tag_table = pd.DataFrame({
    'user_id': tags['userId'],
    'movie_id': tags['movieId'],
    'tag': tags['tag']
})

# =========================
# 4. 导入数据到MySQL
# =========================
print("正在导入电影表数据...")
movie_table.to_sql('movie', engine, if_exists='append', index=False, chunksize=1000)

print("正在导入评分表数据（数据量较大，请耐心等待）...")
rating_table.to_sql('user_rating', engine, if_exists='append', index=False, chunksize=1000)

print("正在导入标签表数据...")
tag_table.to_sql('movie_tag', engine, if_exists='append', index=False, chunksize=1000)

# =========================
# 5. 更新电影的平均评分
# =========================
print("正在计算电影平均评分...")
from sqlalchemy import text

with engine.connect() as conn:
    conn.execute(text("""
        UPDATE movie m
        SET avg_rating = (
            SELECT ROUND(AVG(rating), 2) 
            FROM user_rating r 
            WHERE r.movie_id = m.movie_id
        ),
        rating_count = (
            SELECT COUNT(*) 
            FROM user_rating r 
            WHERE r.movie_id = m.movie_id
        )
    """))
    conn.commit()

print("✅ 所有数据导入完成！")
print(f"   - 电影数量: {len(movie_table)}")
print(f"   - 评分记录: {len(rating_table)}")
print(f"   - 标签记录: {len(tag_table)}")
