"""文件说明：推荐模块接口：提供混合推荐、内容推荐、协同过滤与 SVD 推荐。"""

"""Recommendation-related routes."""

from flask import Blueprint, jsonify, request
import numpy as np
import pymysql

from db import get_db_connection
from recommenders import engine
from utils.auth import get_current_user, login_required
from utils.preference import has_active_preference, serialize_user_preference


recommend_bp = Blueprint("recommend", __name__)


# 函数说明：查询「_fetch_movies_in_order」相关逻辑。
def _fetch_movies_in_order(movie_ids, extra_fields=None):
    """Return active movie details in the same order as movie_ids."""
    if not movie_ids:
        return []

    select_fields = ["movie_id", "title", "genres", "poster_url", "avg_rating"]
    if extra_fields:
        select_fields.extend(extra_fields)

    field_sql = ", ".join(select_fields)
    placeholders = ",".join(["%s"] * len(movie_ids))

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            f"""
            SELECT {field_sql}
            FROM movie
            WHERE status = 1 AND movie_id IN ({placeholders})
            """,
            movie_ids,
        )
        rows = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    movie_map = {row["movie_id"]: row for row in rows}
    return [movie_map[movie_id] for movie_id in movie_ids if movie_id in movie_map]


# 函数说明：处理「_user_preference_table_exists」相关逻辑。
def _user_preference_table_exists(cursor):
    cursor.execute("SHOW TABLES LIKE 'user_preference'")
    return cursor.fetchone() is not None


# 函数说明：查询「_fetch_user_preference」相关逻辑。
def _fetch_user_preference(user_id):
    """Load the current user's saved preference or a default value."""
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        if not _user_preference_table_exists(cursor):
            return serialize_user_preference(None)

        cursor.execute(
            """
            SELECT preferred_genres, era_preference, onboarding_completed
            FROM user_preference
            WHERE user_id = %s
            """,
            (user_id,),
        )
        row = cursor.fetchone()
        return serialize_user_preference(row)
    finally:
        cursor.close()
        conn.close()


# 函数说明：查询「_fetch_user_implicit_feedback」相关逻辑。
def _fetch_user_implicit_feedback(user_id, history_limit=None):
    """Load active favorites and recent active browse history for one user."""
    history_limit = history_limit or engine.RECENT_HISTORY_LIMIT

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            """
            SELECT f.movie_id
            FROM user_favorite f
            JOIN movie m ON f.movie_id = m.movie_id
            WHERE f.user_id = %s AND m.status = 1
            ORDER BY f.create_time DESC
            """,
            (user_id,),
        )
        favorite_movie_ids = [row["movie_id"] for row in cursor.fetchall()]

        cursor.execute(
            """
            SELECT h.movie_id, MAX(h.view_time) AS last_view_time
            FROM user_history h
            JOIN movie m ON h.movie_id = m.movie_id
            WHERE h.user_id = %s AND m.status = 1
            GROUP BY h.movie_id
            ORDER BY last_view_time DESC
            LIMIT %s
            """,
            (user_id, history_limit),
        )
        history_movie_ids = [row["movie_id"] for row in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()

    return favorite_movie_ids, history_movie_ids


# 函数说明：构建「_build_user_content_context」相关逻辑。
def _build_user_content_context(user_id, ratings_df):
    """
    Build one request's content seeds from explicit and implicit feedback.

    Ratings remain the explicit strong signal.
    Favorites and recent history are only used as implicit signals to enrich
    content-based recommendation.

    Comments are intentionally not turned into recommendation scores yet.
    Without sentiment analysis, comment text can be positive, negative or mixed,
    so treating it as a direct preference signal would be noisy.
    """
    favorite_movie_ids, history_movie_ids = _fetch_user_implicit_feedback(user_id)
    content_seed_weights = engine.build_content_seed_weights(
        user_id=user_id,
        ratings_df=ratings_df,
        favorite_movie_ids=favorite_movie_ids,
        history_movie_ids=history_movie_ids,
    )

    exclude_movie_ids = set(ratings_df[ratings_df["user_id"] == user_id]["movie_id"].tolist())
    exclude_movie_ids.update(favorite_movie_ids)
    exclude_movie_ids.update(history_movie_ids)

    return content_seed_weights, exclude_movie_ids


# 函数说明：处理「_get_preference_cold_start_movie_ids」相关逻辑。
def _get_preference_cold_start_movie_ids(user_preference, top_n, state, exclude_movie_ids=None):
    """Use saved preferences to softly re-rank cold-start candidates."""
    if not has_active_preference(user_preference):
        return []

    return engine.get_cold_start_recommendations(
        top_n=top_n,
        exclude_movie_ids=exclude_movie_ids,
        state=state,
        preferred_genres=user_preference["preferred_genres"],
        era_preference=user_preference["era_preference"],
    )

# 看推荐（混合/内容/协同/SVD）
@recommend_bp.route("/hybrid", methods=["GET"])
@login_required
# 函数说明：获取「get_hybrid_recommend」相关逻辑。
def get_hybrid_recommend():
    """Return hybrid recommendation results without changing the response shape."""
    user_id = get_current_user()["user_id"]
    top_n = request.args.get("top_n", 10, type=int)

    try:
        state = engine.get_state()
        ratings_df = state["ratings"]
        user_rating_count = len(ratings_df[ratings_df["user_id"] == user_id])
        user_preference = _fetch_user_preference(user_id)
        content_seed_weights, exclude_movie_ids = _build_user_content_context(user_id, ratings_df)

        if user_rating_count == 0 and not content_seed_weights:
            cold_start_ids = _get_preference_cold_start_movie_ids(
                user_preference=user_preference,
                top_n=top_n,
                state=state,
                exclude_movie_ids=exclude_movie_ids,
            )
            if cold_start_ids:
                rec_result = _fetch_movies_in_order(cold_start_ids, extra_fields=["release_date"])
                return jsonify(
                    {
                        "code": 200,
                        "msg": "推荐成功",
                        "data": rec_result,
                        "is_cold_start": True,
                    }
                )
            return get_hot_recommend()

        top_movie_ids = engine.hybrid_recommend(
            user_id=user_id,
            top_n=top_n,
            state=state,
            content_seed_weights=content_seed_weights,
            exclude_movie_ids=exclude_movie_ids,
            preferred_genres=user_preference["preferred_genres"],
            era_preference=user_preference["era_preference"],
        )
        if not top_movie_ids:
            cold_start_ids = _get_preference_cold_start_movie_ids(
                user_preference=user_preference,
                top_n=top_n,
                state=state,
                exclude_movie_ids=exclude_movie_ids,
            )
            if cold_start_ids:
                top_movie_ids = cold_start_ids
            else:
                return get_hot_recommend()

        rec_result = _fetch_movies_in_order(top_movie_ids, extra_fields=["release_date"])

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
# 函数说明：获取「get_hot_recommend」相关逻辑。
def get_hot_recommend():
    """Return the public hot movie list used by generic fallback flows."""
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
# 函数说明：获取「get_genre_recommend」相关逻辑。
def get_genre_recommend():
    """Return top movies from one genre."""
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
# 函数说明：获取「get_similar_movies」相关逻辑。
def get_similar_movies(movie_id):
    """Return similar movies based on the content similarity matrix."""
    top_n = request.args.get("top_n", 6, type=int)

    try:
        state = engine.get_state()
        movies_df = state["movies"]
        content_sim_matrix_arr = state["content_sim_matrix"]
        content_movie_id_to_idx_map = state["content_movie_id_to_idx"]

        if movie_id not in content_movie_id_to_idx_map:
            return jsonify({"code": 404, "msg": "电影不存在"})

        idx = content_movie_id_to_idx_map[movie_id]
        sim_scores = list(enumerate(content_sim_matrix_arr[idx]))
        sim_scores = sorted(sim_scores, key=lambda item: item[1], reverse=True)
        sim_scores = sim_scores[1 : top_n + 1]
        similar_movie_ids = [movies_df.iloc[item[0]]["movie_id"] for item in sim_scores]
        similar_movies = _fetch_movies_in_order(similar_movie_ids)

        return jsonify({"code": 200, "msg": "获取成功", "data": similar_movies})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})


@recommend_bp.route("/content", methods=["GET"])
@login_required
# 函数说明：获取「get_content_recommend」相关逻辑。
def get_content_recommend():
    """Return content recommendations enhanced by explicit and implicit feedback."""
    user_id = get_current_user()["user_id"]
    top_n = request.args.get("top_n", 10, type=int)

    try:
        state = engine.get_state()
        ratings_df = state["ratings"]
        user_preference = _fetch_user_preference(user_id)
        content_seed_weights, exclude_movie_ids = _build_user_content_context(user_id, ratings_df)

        if not content_seed_weights:
            cold_start_ids = _get_preference_cold_start_movie_ids(
                user_preference=user_preference,
                top_n=top_n,
                state=state,
                exclude_movie_ids=exclude_movie_ids,
            )
            if cold_start_ids:
                rec_movies = _fetch_movies_in_order(cold_start_ids)
                return jsonify({"code": 200, "msg": "推荐成功", "data": rec_movies})
            return get_hot_recommend()

        recommend_ids = engine.get_content_recommendations(
            seed_movie_weights=content_seed_weights,
            top_n=top_n,
            exclude_movie_ids=exclude_movie_ids,
            state=state,
            preferred_genres=user_preference["preferred_genres"],
            era_preference=user_preference["era_preference"],
        )
        if not recommend_ids:
            cold_start_ids = _get_preference_cold_start_movie_ids(
                user_preference=user_preference,
                top_n=top_n,
                state=state,
                exclude_movie_ids=exclude_movie_ids,
            )
            if cold_start_ids:
                recommend_ids = cold_start_ids
            else:
                return get_hot_recommend()

        rec_movies = _fetch_movies_in_order(recommend_ids)

        return jsonify({"code": 200, "msg": "推荐成功", "data": rec_movies})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"推荐失败：{str(exc)}"})


@recommend_bp.route("/collaborative", methods=["GET"])
@login_required
# 函数说明：获取「get_collaborative_recommend」相关逻辑。
def get_collaborative_recommend():
    """Return item-based collaborative filtering recommendations."""
    user_id = get_current_user()["user_id"]
    top_n = request.args.get("top_n", 10, type=int)

    try:
        state = engine.get_state()
        ratings_df = state["ratings"]
        user_movie_matrix_df = state["user_movie_matrix"]
        item_sim_matrix_arr = state["item_sim_matrix"]
        item_movie_id_to_idx_map = state["item_movie_id_to_idx"]
        active_movie_ids = set(state["movies"]["movie_id"].tolist())

        if user_id not in user_movie_matrix_df.index or len(item_sim_matrix_arr) == 0:
            return get_hot_recommend()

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

        movie_scores = list(enumerate(scores))
        movie_scores = sorted(movie_scores, key=lambda item: item[1], reverse=True)

        watched_movies = ratings_df[ratings_df["user_id"] == user_id]["movie_id"].tolist()
        recommend_ids = []
        for idx, score in movie_scores:
            movie_id = user_movie_matrix_df.columns[idx]
            if movie_id in active_movie_ids and movie_id not in watched_movies and score > 0:
                recommend_ids.append(movie_id)
            if len(recommend_ids) >= top_n:
                break

        rec_movies = _fetch_movies_in_order(recommend_ids)

        return jsonify({"code": 200, "msg": "推荐成功", "data": rec_movies})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"推荐失败：{str(exc)}"})


@recommend_bp.route("/svd", methods=["GET"])
@login_required
# 函数说明：获取「get_svd_recommend」相关逻辑。
def get_svd_recommend():
    """Return matrix factorization recommendations."""
    user_id = get_current_user()["user_id"]
    top_n = request.args.get("top_n", 10, type=int)

    try:
        state = engine.get_state()
        ratings_df = state["ratings"]
        active_movie_ids = set(state["movies"]["movie_id"].tolist())
        svd_pred_df_local = state["svd_pred_df"]

        if len(svd_pred_df_local) == 0 or user_id not in svd_pred_df_local.index:
            return get_hot_recommend()

        user_preds = svd_pred_df_local.loc[user_id]
        watched_movies = ratings_df[ratings_df["user_id"] == user_id]["movie_id"].tolist()
        user_preds = user_preds.drop(watched_movies, errors="ignore")
        user_preds = user_preds[user_preds.index.isin(active_movie_ids)]

        top_preds = user_preds.sort_values(ascending=False).head(top_n)
        top_movie_ids = top_preds.index.tolist()
        rec_movies = _fetch_movies_in_order(top_movie_ids)
        for movie in rec_movies:
            movie["predict_score"] = float(top_preds[movie["movie_id"]])

        return jsonify({"code": 200, "msg": "推荐成功", "data": rec_movies})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"推荐失败：{str(exc)}"})
