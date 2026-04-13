"""推荐相关接口。"""

from flask import Blueprint, jsonify, request
import numpy as np
import pymysql

from db import get_db_connection
from recommenders import engine


recommend_bp = Blueprint("recommend", __name__)


@recommend_bp.route("/hybrid", methods=["GET"])
def get_hybrid_recommend():
    """融合三种推荐结果，并返回对应电影详情。"""
    user_id = request.args.get("user_id", type=int)
    top_n = request.args.get("top_n", 10, type=int)

    if not user_id:
        return jsonify({"code": 400, "msg": "用户ID不能为空"})

    try:
        user_rating_count = len(engine.ratings[engine.ratings["user_id"] == user_id])
        if user_rating_count == 0:
            return get_hot_recommend()

        top_movie_ids = engine.hybrid_recommend(user_id=user_id, top_n=top_n)

        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        try:
            if not top_movie_ids:
                rec_result = []
            else:
                format_strings = ",".join(["%s"] * len(top_movie_ids))
                cursor.execute(
                    f"""
                    SELECT movie_id, title, genres, release_date, poster_url, avg_rating
                    FROM movie
                    WHERE movie_id IN ({format_strings})
                    """,
                    top_movie_ids,
                )
                rec_movies = cursor.fetchall()
                rec_movies_dict = {movie["movie_id"]: movie for movie in rec_movies}
                rec_result = [
                    rec_movies_dict[movie_id]
                    for movie_id in top_movie_ids
                    if movie_id in rec_movies_dict
                ]
        finally:
            cursor.close()
            conn.close()

        return jsonify(
            {
                "code": 200,
                "msg": "推荐成功",
                "data": rec_result,
                "is_cold_start": user_rating_count < 5,
            }
        )
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"推荐失败：{str(exc)}"})


@recommend_bp.route("/hot", methods=["GET"])
def get_hot_recommend():
    """返回冷启动场景下使用的热门电影。"""
    top_n = request.args.get("top_n", 10, type=int)

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            """
            SELECT movie_id, title, genres, release_date, poster_url, avg_rating, rating_count
            FROM movie
            WHERE status = 1 AND rating_count > 0
            ORDER BY rating_count DESC, avg_rating DESC
            LIMIT %s
            """,
            (top_n,),
        )
        movies = cursor.fetchall()
        return jsonify({"code": 200, "msg": "获取成功", "data": movies})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@recommend_bp.route("/by-genre", methods=["GET"])
def get_genre_recommend():
    """返回指定类型下评分较高的电影。"""
    genre = request.args.get("genre", "")
    top_n = request.args.get("top_n", 10, type=int)

    if not genre:
        return jsonify({"code": 400, "msg": "类型不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            """
            SELECT movie_id, title, genres, release_date, poster_url, avg_rating
            FROM movie
            WHERE status = 1 AND genres LIKE %s
            ORDER BY avg_rating DESC, rating_count DESC
            LIMIT %s
            """,
            (f"%{genre}%", top_n),
        )
        movies = cursor.fetchall()
        return jsonify({"code": 200, "msg": "获取成功", "data": movies})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@recommend_bp.route("/similar/<int:movie_id>", methods=["GET"])
def get_similar_movies(movie_id):
    """根据内容相似度矩阵返回相似电影。"""
    top_n = request.args.get("top_n", 6, type=int)

    try:
        if movie_id not in engine.content_movie_id_to_idx:
            return jsonify({"code": 404, "msg": "电影不存在"})

        idx = engine.content_movie_id_to_idx[movie_id]
        sim_scores = list(enumerate(engine.content_sim_matrix[idx]))
        sim_scores = sorted(sim_scores, key=lambda item: item[1], reverse=True)
        sim_scores = sim_scores[1 : top_n + 1]
        similar_movie_ids = [
            engine.movies.iloc[item[0]]["movie_id"]
            for item in sim_scores
        ]

        if not similar_movie_ids:
            return jsonify({"code": 200, "msg": "获取成功", "data": []})

        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        try:
            format_strings = ",".join(["%s"] * len(similar_movie_ids))
            cursor.execute(
                f"""
                SELECT movie_id, title, genres, poster_url, avg_rating
                FROM movie
                WHERE movie_id IN ({format_strings})
                """,
                similar_movie_ids,
            )
            similar_movies = cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

        return jsonify({"code": 200, "msg": "获取成功", "data": similar_movies})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})


@recommend_bp.route("/content", methods=["GET"])
def get_content_recommend():
    """根据用户高评分电影返回内容相似的推荐结果。"""
    user_id = request.args.get("user_id", type=int)
    top_n = request.args.get("top_n", 10, type=int)

    if not user_id:
        return jsonify({"code": 400, "msg": "用户ID不能为空"})

    try:
        user_likes = engine.ratings[
            (engine.ratings["user_id"] == user_id) & (engine.ratings["rating"] >= 4.0)
        ]

        if len(user_likes) == 0:
            return get_hot_recommend()

        scores = np.zeros(len(engine.movies))
        for _, row in user_likes.iterrows():
            movie_id = row["movie_id"]
            rating = row["rating"]
            if movie_id in engine.content_movie_id_to_idx:
                idx = engine.content_movie_id_to_idx[movie_id]
                scores += engine.content_sim_matrix[idx] * rating

        movie_scores = list(enumerate(scores))
        movie_scores = sorted(movie_scores, key=lambda item: item[1], reverse=True)

        watched_movies = engine.ratings[engine.ratings["user_id"] == user_id]["movie_id"].tolist()
        recommend_ids = []
        for idx, score in movie_scores:
            movie_id = engine.movies.iloc[idx]["movie_id"]
            if movie_id not in watched_movies and score > 0:
                recommend_ids.append(movie_id)
            if len(recommend_ids) >= top_n:
                break

        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        try:
            if not recommend_ids:
                rec_movies = []
            else:
                format_strings = ",".join(["%s"] * len(recommend_ids))
                cursor.execute(
                    f"""
                    SELECT movie_id, title, genres, poster_url, avg_rating
                    FROM movie
                    WHERE movie_id IN ({format_strings})
                    """,
                    recommend_ids,
                )
                rec_movies = cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

        return jsonify({"code": 200, "msg": "推荐成功", "data": rec_movies})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"推荐失败：{str(exc)}"})


@recommend_bp.route("/collaborative", methods=["GET"])
def get_collaborative_recommend():
    """基于物品的协同过滤推荐。"""
    user_id = request.args.get("user_id", type=int)
    top_n = request.args.get("top_n", 10, type=int)

    if not user_id:
        return jsonify({"code": 400, "msg": "用户ID不能为空"})

    try:
        if user_id not in engine.user_movie_matrix.index or len(engine.item_sim_matrix) == 0:
            return get_hot_recommend()

        user_ratings = engine.user_movie_matrix.loc[user_id]
        watched = user_ratings[user_ratings > 0]

        scores = np.zeros(engine.item_sim_matrix.shape[0])
        sim_sums = np.zeros(engine.item_sim_matrix.shape[0])

        for movie_id, rating in watched.items():
            if movie_id in engine.item_movie_id_to_idx:
                idx = engine.item_movie_id_to_idx[movie_id]
                scores += engine.item_sim_matrix[idx] * rating
                sim_sums += engine.item_sim_matrix[idx]

        sim_sums[sim_sums == 0] = 1
        scores = scores / sim_sums

        movie_scores = list(enumerate(scores))
        movie_scores = sorted(movie_scores, key=lambda item: item[1], reverse=True)

        watched_movies = engine.ratings[engine.ratings["user_id"] == user_id]["movie_id"].tolist()
        recommend_ids = []
        for idx, score in movie_scores:
            movie_id = engine.user_movie_matrix.columns[idx]
            if movie_id not in watched_movies and score > 0:
                recommend_ids.append(movie_id)
            if len(recommend_ids) >= top_n:
                break

        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        try:
            if not recommend_ids:
                rec_movies = []
            else:
                format_strings = ",".join(["%s"] * len(recommend_ids))
                cursor.execute(
                    f"""
                    SELECT movie_id, title, genres, poster_url, avg_rating
                    FROM movie
                    WHERE movie_id IN ({format_strings})
                    """,
                    recommend_ids,
                )
                rec_movies = cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

        return jsonify({"code": 200, "msg": "推荐成功", "data": rec_movies})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"推荐失败：{str(exc)}"})


@recommend_bp.route("/svd", methods=["GET"])
def get_svd_recommend():
    """基于矩阵分解的推荐结果。"""
    user_id = request.args.get("user_id", type=int)
    top_n = request.args.get("top_n", 10, type=int)

    if not user_id:
        return jsonify({"code": 400, "msg": "用户ID不能为空"})

    try:
        if len(engine.svd_pred_df) == 0 or user_id not in engine.svd_pred_df.index:
            return get_hot_recommend()

        user_preds = engine.svd_pred_df.loc[user_id]
        watched_movies = engine.ratings[engine.ratings["user_id"] == user_id]["movie_id"].tolist()
        user_preds = user_preds.drop(watched_movies, errors="ignore")

        top_preds = user_preds.sort_values(ascending=False).head(top_n)
        top_movie_ids = top_preds.index.tolist()

        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        try:
            if not top_movie_ids:
                rec_movies = []
            else:
                format_strings = ",".join(["%s"] * len(top_movie_ids))
                cursor.execute(
                    f"""
                    SELECT movie_id, title, genres, poster_url, avg_rating
                    FROM movie
                    WHERE movie_id IN ({format_strings})
                    """,
                    top_movie_ids,
                )
                rec_movies = cursor.fetchall()
                for movie in rec_movies:
                    movie["predict_score"] = float(top_preds[movie["movie_id"]])
        finally:
            cursor.close()
            conn.close()

        return jsonify({"code": 200, "msg": "推荐成功", "data": rec_movies})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"推荐失败：{str(exc)}"})
