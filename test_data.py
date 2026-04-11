"""
test_data.py
"""
import pandas as pd

# 读取评分数据
ratings = pd.read_csv("data/ml-latest-small/ratings.csv")
movies = pd.read_csv("data/ml-latest-small/movies.csv")

print("评分数据：")
print(ratings.head())

print("\n电影数据：")
print(movies.head())

print("\n数据规模：")
print(f"用户数: {ratings['userId'].nunique()}")
print(f"电影数: {ratings['movieId'].nunique()}")
print(f"评分数: {len(ratings)}")