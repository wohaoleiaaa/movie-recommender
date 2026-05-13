"""文件说明：交互模块接口：处理评分、收藏、评论和浏览历史。"""

"""用户交互相关接口，例如评分、收藏、评论。"""

from threading import Thread

from flask import Blueprint, jsonify, request
import pymysql

from db import get_db_connection
from recommenders import engine
from utils.auth import get_current_user, login_required


interact_bp = Blueprint("interact", __name__)

# 评分、收藏、评论、浏览历史
@interact_bp.route("/rate", methods=["POST"])
@login_required
# 函数说明：处理「user_rate_movie」相关逻辑。
def user_rate_movie():
    """写入评分，并刷新缓存中的推荐矩阵。"""
    data = request.get_json() or {}
    user_id = get_current_user()["user_id"]
    movie_id = data.get("movie_id")
    rating = data.get("rating")

    if movie_id is None or rating is None:
        return jsonify({"code": 400, "msg": "参数不能为空"})

    try:
        rating = float(rating)
        if rating < 0.5 or rating > 10.0:
            return jsonify({"code": 400, "msg": "评分必须在0.5-10.0之间"})
    except (TypeError, ValueError):
        return jsonify({"code": 400, "msg": "评分格式错误"})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            "SELECT id, rating FROM user_rating WHERE user_id = %s AND movie_id = %s",
            (user_id, movie_id),
        )
        existing_rating = cursor.fetchone()

        cursor.execute(
            "SELECT avg_rating, rating_count FROM movie WHERE movie_id = %s",
            (movie_id,),
        )
        movie_info = cursor.fetchone()
        if not movie_info:
            return jsonify({"code": 404, "msg": "电影不存在"})

        old_avg = float(movie_info["avg_rating"]) if movie_info["avg_rating"] else 0
        old_count = int(movie_info["rating_count"]) if movie_info["rating_count"] else 0

        if existing_rating:
            cursor.execute(
                "UPDATE user_rating SET rating = %s WHERE user_id = %s AND movie_id = %s",
                (rating, user_id, movie_id),
            )
            new_avg = round(
                (old_avg * old_count - float(existing_rating["rating"]) + rating) / old_count,
                2,
            )
        else:
            cursor.execute(
                "INSERT INTO user_rating (user_id, movie_id, rating) VALUES (%s, %s, %s)",
                (user_id, movie_id, rating),
            )
            new_count = old_count + 1
            new_avg = round((old_avg * old_count + rating) / new_count, 2)
            old_count = new_count

        cursor.execute(
            "UPDATE movie SET avg_rating = %s, rating_count = %s WHERE movie_id = %s",
            (new_avg, old_count, movie_id),
        )
        conn.commit()

        try:
            Thread(target=engine.refresh_ratings, daemon=True).start()
        except Exception:
            pass

        return jsonify(
            {
                "code": 200,
                "msg": "评分成功",
                "data": {
                    "new_avg_rating": new_avg,
                    "rating_count": old_count,
                },
            }
        )
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"评分失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@interact_bp.route("/favorite/toggle", methods=["POST"])
@login_required
# 函数说明：切换「toggle_favorite」相关逻辑。
def toggle_favorite():
    """切换当前用户对某部电影的收藏状态。"""
    data = request.get_json() or {}
    user_id = get_current_user()["user_id"]
    movie_id = data.get("movie_id")

    if movie_id is None:
        return jsonify({"code": 400, "msg": "参数不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            "SELECT id FROM user_favorite WHERE user_id = %s AND movie_id = %s",
            (user_id, movie_id),
        )
        existing = cursor.fetchone()

        if existing:
            cursor.execute("DELETE FROM user_favorite WHERE id = %s", (existing["id"],))
            cursor.execute(
                "UPDATE movie SET favorite_count = favorite_count - 1 WHERE movie_id = %s",
                (movie_id,),
            )
            is_favorite = False
            msg = "取消收藏成功"
        else:
            cursor.execute(
                "INSERT INTO user_favorite (user_id, movie_id) VALUES (%s, %s)",
                (user_id, movie_id),
            )
            cursor.execute(
                "UPDATE movie SET favorite_count = favorite_count + 1 WHERE movie_id = %s",
                (movie_id,),
            )
            is_favorite = True
            msg = "收藏成功"

        conn.commit()
        return jsonify({"code": 200, "msg": msg, "data": {"is_favorite": is_favorite}})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"操作失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@interact_bp.route("/favorites", methods=["GET"])
@login_required
# 函数说明：获取「get_favorites」相关逻辑。
def get_favorites():
    """返回分页后的收藏列表。"""
    user_id = get_current_user()["user_id"]
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 20))

    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT COUNT(*) AS total FROM user_favorite WHERE user_id = %s", (user_id,))
        total = cursor.fetchone()["total"]

        cursor.execute(
            """
            SELECT m.movie_id, m.title, m.genres, m.poster_url, m.avg_rating,
                   f.create_time AS favorite_time
            FROM user_favorite f
            JOIN movie m ON f.movie_id = m.movie_id
            WHERE f.user_id = %s
            ORDER BY f.create_time DESC
            LIMIT %s OFFSET %s
            """,
            (user_id, page_size, offset),
        )
        favorites = cursor.fetchall()

        for favorite in favorites:
            if favorite.get("favorite_time"):
                favorite["favorite_time"] = favorite["favorite_time"].strftime("%Y-%m-%d %H:%M:%S")

        return jsonify(
            {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "list": favorites,
                    "total": total,
                    "page": page,
                    "page_size": page_size,
                },
            }
        )
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@interact_bp.route("/comment", methods=["POST"])
@login_required
# 函数说明：新增「add_comment」相关逻辑。
def add_comment():
    """为电影新增一条用户评论。"""
    data = request.get_json() or {}
    user_id = get_current_user()["user_id"]
    movie_id = data.get("movie_id")
    content = data.get("content")

    if not all([movie_id, content]):
        return jsonify({"code": 400, "msg": "参数不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO movie_comment (user_id, movie_id, content, status)
            VALUES (%s, %s, %s, %s)
            """,
            (user_id, movie_id, content, 2),
        )
        conn.commit()
        return jsonify({"code": 200, "msg": "评论已提交，等待审核"})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"评论失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@interact_bp.route("/comments/<int:movie_id>", methods=["GET"])
# 函数说明：获取「get_comments」相关逻辑。
def get_comments(movie_id):
    """返回某部电影分页后的可见评论。"""
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 20))

    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            "SELECT COUNT(*) AS total FROM movie_comment WHERE movie_id = %s AND status = 1",
            (movie_id,),
        )
        total = cursor.fetchone()["total"]

        cursor.execute(
            """
            SELECT c.id, c.content, c.create_time, u.user_id, u.nickname, u.avatar
            FROM movie_comment c
            JOIN user u ON c.user_id = u.user_id
            WHERE c.movie_id = %s AND c.status = 1
            ORDER BY c.create_time DESC
            LIMIT %s OFFSET %s
            """,
            (movie_id, page_size, offset),
        )
        comments = cursor.fetchall()

        for comment in comments:
            if comment.get("create_time"):
                comment["create_time"] = comment["create_time"].strftime("%Y-%m-%d %H:%M:%S")

        return jsonify(
            {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "list": comments,
                    "total": total,
                    "page": page,
                    "page_size": page_size,
                },
            }
        )
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@interact_bp.route("/history", methods=["POST"])
@login_required
# 函数说明：新增「add_history」相关逻辑。
def add_history():
    """用户打开电影时写入一条浏览历史。"""
    data = request.get_json() or {}
    user_id = get_current_user()["user_id"]
    movie_id = data.get("movie_id")

    if movie_id is None:
        return jsonify({"code": 400, "msg": "参数不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO user_history (user_id, movie_id) VALUES (%s, %s)",
            (user_id, movie_id),
        )
        conn.commit()
        return jsonify({"code": 200, "msg": "记录成功"})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"记录失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@interact_bp.route("/history", methods=["GET"])
@login_required
# 函数说明：获取「get_history」相关逻辑。
def get_history():
    """返回分页后的浏览历史。"""
    user_id = get_current_user()["user_id"]
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 20))

    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            "SELECT COUNT(DISTINCT movie_id) AS total FROM user_history WHERE user_id = %s",
            (user_id,),
        )
        total = cursor.fetchone()["total"]

        cursor.execute(
            """
            SELECT m.movie_id, m.title, m.genres, m.poster_url, m.avg_rating,
                   MAX(h.view_time) AS last_view_time
            FROM user_history h
            JOIN movie m ON h.movie_id = m.movie_id
            WHERE h.user_id = %s
            GROUP BY m.movie_id, m.title, m.genres, m.poster_url, m.avg_rating
            ORDER BY last_view_time DESC
            LIMIT %s OFFSET %s
            """,
            (user_id, page_size, offset),
        )
        history = cursor.fetchall()

        for item in history:
            if item.get("last_view_time"):
                item["last_view_time"] = item["last_view_time"].strftime("%Y-%m-%d %H:%M:%S")

        return jsonify(
            {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "list": history,
                    "total": total,
                    "page": page,
                    "page_size": page_size,
                },
            }
        )
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@interact_bp.route("/ratings", methods=["GET"])
@login_required
# 函数说明：获取「get_user_ratings」相关逻辑。
def get_user_ratings():
    """返回用户中心展示的评分历史。"""
    user_id = get_current_user()["user_id"]
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 20))

    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT COUNT(*) AS total FROM user_rating WHERE user_id = %s", (user_id,))
        total = cursor.fetchone()["total"]

        cursor.execute(
            """
            SELECT m.movie_id, m.title, m.genres, m.poster_url, r.rating,
                   r.create_time AS rating_time
            FROM user_rating r
            JOIN movie m ON r.movie_id = m.movie_id
            WHERE r.user_id = %s
            ORDER BY r.create_time DESC
            LIMIT %s OFFSET %s
            """,
            (user_id, page_size, offset),
        )
        ratings_list = cursor.fetchall()

        for rating in ratings_list:
            if rating.get("rating_time"):
                rating["rating_time"] = rating["rating_time"].strftime("%Y-%m-%d %H:%M:%S")
            if rating.get("rating") is not None:
                rating["rating"] = float(rating["rating"])

        return jsonify(
            {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "list": ratings_list,
                    "total": total,
                    "page": page,
                    "page_size": page_size,
                },
            }
        )
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()
