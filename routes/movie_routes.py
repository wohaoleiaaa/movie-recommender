"""电影列表和详情相关接口。"""

from flask import Blueprint, jsonify, request
import pymysql

from db import get_db_connection
from recommenders import engine
from utils.auth import admin_required, get_current_user


movie_bp = Blueprint("movie", __name__)


@movie_bp.route("/list", methods=["GET"])
def get_movie_list():
    """返回支持分页、搜索和类型筛选的电影列表。"""
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 20))
    keyword = request.args.get("keyword", "")
    genre = request.args.get("genre", "")
    sort = request.args.get("sort", "")

    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        where_clauses = ["status = 1"]
        params = []

        if keyword:
            where_clauses.append("title LIKE %s")
            params.append(f"%{keyword}%")
        if genre:
            where_clauses.append("genres LIKE %s")
            params.append(f"%{genre}%")

        where_sql = " AND ".join(where_clauses)
        order_sql = "movie_id"
        if sort == "latest":
            order_sql = "create_time DESC, movie_id DESC"
        elif sort == "hot":
            order_sql = "rating_count DESC, avg_rating DESC, movie_id DESC"

        cursor.execute(f"SELECT COUNT(*) AS total FROM movie WHERE {where_sql}", params)
        total = cursor.fetchone()["total"]

        cursor.execute(
            f"""
            SELECT movie_id, title, genres, release_date, director, actors,
                   poster_url, avg_rating, rating_count, view_count, favorite_count
            FROM movie
            WHERE {where_sql}
            ORDER BY {order_sql}
            LIMIT %s OFFSET %s
            """,
            params + [page_size, offset],
        )
        movie_list = cursor.fetchall()

        return jsonify(
            {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "list": movie_list,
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


@movie_bp.route("/detail/<int:movie_id>", methods=["GET"])
def get_movie_detail(movie_id):
    """返回电影完整详情以及当前用户的交互状态。"""
    current_user = get_current_user()
    user_id = current_user["user_id"] if current_user else None

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            "UPDATE movie SET view_count = view_count + 1 WHERE movie_id = %s AND status = 1",
            (movie_id,),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            return jsonify({"code": 404, "msg": "电影不存在或已下架"})

        cursor.execute("SELECT * FROM movie WHERE movie_id = %s AND status = 1", (movie_id,))
        movie = cursor.fetchone()
        if not movie:
            conn.rollback()
            return jsonify({"code": 404, "msg": "电影不存在或已下架"})

        if movie.get("create_time"):
            movie["create_time"] = movie["create_time"].strftime("%Y-%m-%d %H:%M:%S")
        if movie.get("update_time"):
            movie["update_time"] = movie["update_time"].strftime("%Y-%m-%d %H:%M:%S")

        movie["user_rating"] = None
        movie["is_favorite"] = False
        if user_id:
            cursor.execute(
                "SELECT rating FROM user_rating WHERE user_id = %s AND movie_id = %s",
                (user_id, movie_id),
            )
            rating = cursor.fetchone()
            if rating:
                movie["user_rating"] = float(rating["rating"])

            cursor.execute(
                "SELECT id FROM user_favorite WHERE user_id = %s AND movie_id = %s",
                (user_id, movie_id),
            )
            movie["is_favorite"] = cursor.fetchone() is not None

        conn.commit()

        return jsonify({"code": 200, "msg": "获取成功", "data": movie})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@movie_bp.route("/genres", methods=["GET"])
def get_genres():
    """返回前端筛选器使用的去重电影类型列表。"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT DISTINCT genres FROM movie WHERE status = 1 AND genres IS NOT NULL")
        results = cursor.fetchall()
        genres_set = set()
        for row in results:
            if row[0]:
                for genre in row[0].split("|"):
                    genres_set.add(genre.strip())
        return jsonify({"code": 200, "msg": "获取成功", "data": sorted(list(genres_set))})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@movie_bp.route("/update", methods=["POST"])
@admin_required
def update_movie():
    """保留原有电影更新接口，兼容当前前端调用。"""
    data = request.get_json() or {}
    movie_id = data.get("movie_id")

    if not movie_id:
        return jsonify({"code": 400, "msg": "电影ID不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        update_fields = []
        params = []
        for field in [
            "title",
            "genres",
            "release_date",
            "director",
            "actors",
            "description",
            "poster_url",
            "status",
        ]:
            if field in data:
                update_fields.append(f"{field} = %s")
                params.append(data[field])

        if not update_fields:
            return jsonify({"code": 400, "msg": "没有要更新的字段"})

        params.append(movie_id)
        cursor.execute(
            f"UPDATE movie SET {', '.join(update_fields)} WHERE movie_id = %s",
            params,
        )
        conn.commit()
        sync_ok = engine.refresh_all()
        msg = "更新成功" if sync_ok else "更新成功，但推荐引擎同步失败，请重启后端"
        return jsonify({"code": 200, "msg": msg})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"更新失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()
