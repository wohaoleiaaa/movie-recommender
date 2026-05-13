"""文件说明：排行榜接口模块：按热度、评分、收藏和浏览等维度返回榜单。"""

"""电影排行榜接口。"""

from flask import Blueprint, jsonify, request
import pymysql

from db import get_db_connection


ranking_bp = Blueprint("ranking", __name__)


# 函数说明：处理「_safe_int」相关逻辑。
def _safe_int(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


RANKING_ORDER = {
    "hot": "rating_count DESC, avg_rating DESC, movie_id DESC",
    "rating": "avg_rating DESC, rating_count DESC, movie_id DESC",
    "favorite": "favorite_count DESC, avg_rating DESC, movie_id DESC",
    "view": "view_count DESC, avg_rating DESC, movie_id DESC",
}


@ranking_bp.route("/list", methods=["GET"])
# 函数说明：获取「get_ranking_list」相关逻辑。
def get_ranking_list():
    """返回前台排行榜电影列表。"""
    ranking_type = request.args.get("type", "hot").strip()
    genre = request.args.get("genre", "").strip()
    page = max(1, _safe_int(request.args.get("page"), 1))
    page_size = _safe_int(request.args.get("page_size"), 20)
    page_size = min(max(1, page_size), 50)
    offset = (page - 1) * page_size

    if ranking_type not in RANKING_ORDER:
        ranking_type = "hot"

    where_clauses = ["status = 1"]
    params = []
    if ranking_type == "rating":
        where_clauses.append("rating_count >= %s")
        params.append(50)
    if genre and genre != "全部":
        where_clauses.append("genres LIKE %s")
        params.append(f"%{genre}%")

    where_sql = " AND ".join(where_clauses)
    order_sql = RANKING_ORDER[ranking_type]

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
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
