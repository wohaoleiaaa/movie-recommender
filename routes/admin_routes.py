"""文件说明：管理后台接口模块：用于电影、用户、评论和观看来源维护。"""

"""管理员专用接口。"""

from flask import Blueprint, jsonify, request
import pymysql

from db import get_db_connection
from recommenders import engine
from utils.auth import admin_required, get_current_user


admin_bp = Blueprint("admin", __name__)

MANUAL_MOVIE_ID_START = 1000000000
WATCH_SOURCE_TYPES = {"watch", "search", "homepage"}


# 函数说明：处理「_generate_manual_movie_id」相关逻辑。
def _generate_manual_movie_id(cursor):
    """为后台手动新增电影分配保留区间内的主键。"""
    cursor.execute(
        """
        SELECT MAX(movie_id) AS max_id
        FROM movie
        WHERE movie_id >= %s
        """,
        (MANUAL_MOVIE_ID_START,),
    )
    row = cursor.fetchone()
    if row and row[0]:
        return int(row[0]) + 1
    return MANUAL_MOVIE_ID_START


# 函数说明：刷新「_refresh_recommender_message」相关逻辑。
def _refresh_recommender_message(success_msg):
    """后台电影数据改动后统一返回推荐引擎同步结果。"""
    sync_ok = engine.refresh_all()
    if sync_ok:
        return success_msg
    return f"{success_msg}，但推荐引擎同步失败，请重启后端"


# 函数说明：处理「_safe_int」相关逻辑。
def _safe_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


# 函数说明：规范化「_normalize_watch_source_payload」相关逻辑。
def _normalize_watch_source_payload(data):
    source_type = (data.get("source_type") or "search").strip()
    if source_type not in WATCH_SOURCE_TYPES:
        source_type = "search"

    return {
        "id": data.get("id"),
        "movie_id": _safe_int(data.get("movie_id"), None),
        "platform_name": (data.get("platform_name") or "").strip(),
        "platform_url": (data.get("platform_url") or "").strip(),
        "source_type": source_type,
        "note": (data.get("note") or "").strip(),
        "sort_order": _safe_int(data.get("sort_order"), 0),
        "status": 1 if _safe_int(data.get("status"), 1) == 1 else 0,
    }


# 函数说明：校验「_validate_watch_source_payload」相关逻辑。
def _validate_watch_source_payload(payload):
    if not payload["movie_id"]:
        return "电影ID不能为空"
    if not payload["platform_name"]:
        return "平台名称不能为空"
    if not payload["platform_url"]:
        return "平台链接不能为空"
    if not payload["platform_url"].startswith(("http://", "https://")):
        return "平台链接必须以 http:// 或 https:// 开头"
    return ""


@admin_bp.route("/stats", methods=["GET"])
@admin_required
# 函数说明：获取「get_admin_stats」相关逻辑。
def get_admin_stats():
    """返回后台仪表盘统计数据和热门电影排行。"""
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT COUNT(*) AS count FROM user")
        user_count = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) AS count FROM movie")
        movie_count = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) AS count FROM movie WHERE status = 1")
        active_movie_count = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) AS count FROM user_rating")
        rating_count = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) AS count FROM movie_comment")
        comment_count = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) AS count FROM movie_comment WHERE status = 2")
        pending_comment_count = cursor.fetchone()["count"]

        cursor.execute(
            """
            SELECT movie_id, title, genres, avg_rating, rating_count, view_count
            FROM movie
            WHERE status = 1
            ORDER BY rating_count DESC, avg_rating DESC
            LIMIT 10
            """
        )
        hot_movies = cursor.fetchall()
        for index, movie in enumerate(hot_movies, 1):
            movie["rank"] = index

        return jsonify(
            {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "stats": {
                        "user_count": user_count,
                        "movie_count": movie_count,
                        "active_movie_count": active_movie_count,
                        "rating_count": rating_count,
                        "comment_count": comment_count,
                        "pending_comment_count": pending_comment_count,
                    },
                    "hot_movies": hot_movies,
                },
            }
        )
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@admin_bp.route("/movies", methods=["GET"])
@admin_required
# 函数说明：处理「admin_get_movies」相关逻辑。
def admin_get_movies():
    """返回管理员表格使用的分页电影数据。"""
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))
    keyword = request.args.get("keyword", "").strip()
    genre = request.args.get("genre", "all").strip()
    year = request.args.get("year", "all").strip()

    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        where_clauses = []
        params = []
        if keyword:
            where_clauses.append("title LIKE %s")
            params.append(f"%{keyword}%")
        if genre and genre != "all":
            where_clauses.append("genres LIKE %s")
            params.append(f"%{genre}%")
        if year and year != "all":
            where_clauses.append("LEFT(release_date, 4) = %s")
            params.append(year)

        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"

        cursor.execute(f"SELECT COUNT(*) AS total FROM movie WHERE {where_sql}", params)
        total = cursor.fetchone()["total"]

        cursor.execute(
            f"""
            SELECT movie_id, title, genres, release_date, director, actors,
                   poster_url, avg_rating, rating_count, status
            FROM movie
            WHERE {where_sql}
            ORDER BY movie_id
            LIMIT %s OFFSET %s
            """,
            params + [page_size, offset],
        )
        movies = cursor.fetchall()

        return jsonify(
            {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "list": movies,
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


@admin_bp.route("/movie/filter-options", methods=["GET"])
@admin_required
# 函数说明：处理「admin_get_movie_filter_options」相关逻辑。
def admin_get_movie_filter_options():
    """返回电影管理页筛选项。"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT DISTINCT genres FROM movie WHERE genres IS NOT NULL AND genres <> ''")
        genre_rows = cursor.fetchall()
        genres = set()
        for row in genre_rows:
            for item in (row[0] or "").split("|"):
                genre = item.strip()
                if genre:
                    genres.add(genre)

        cursor.execute(
            """
            SELECT DISTINCT LEFT(release_date, 4) AS year
            FROM movie
            WHERE release_date IS NOT NULL
              AND release_date <> ''
              AND LEFT(release_date, 4) REGEXP '^[0-9]{4}$'
            ORDER BY year DESC
            """
        )
        years = [row[0] for row in cursor.fetchall() if row[0]]

        return jsonify(
            {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "genres": sorted(genres),
                    "years": years,
                },
            }
        )
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@admin_bp.route("/movie/add", methods=["POST"])
@admin_required
# 函数说明：处理「admin_add_movie」相关逻辑。
def admin_add_movie():
    """在后台管理页面新增电影记录。"""
    data = request.get_json() or {}

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        movie_id = data.get("movie_id")
        if movie_id in (None, ""):
            movie_id = _generate_manual_movie_id(cursor)

        cursor.execute(
            """
            INSERT INTO movie (
                movie_id, title, genres, release_date, director, actors,
                description, poster_url, status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 1)
            """,
            (
                movie_id,
                data.get("title"),
                data.get("genres"),
                data.get("release_date"),
                data.get("director"),
                data.get("actors"),
                data.get("description"),
                data.get("poster_url"),
            ),
        )
        conn.commit()
        return jsonify(
            {
                "code": 200,
                "msg": _refresh_recommender_message("添加成功"),
                "data": {"movie_id": movie_id},
            }
        )
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"添加失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@admin_bp.route("/movie/update", methods=["POST"])
@admin_required
# 函数说明：处理「admin_update_movie」相关逻辑。
def admin_update_movie():
    """在后台管理页面更新可编辑的电影字段。"""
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
        return jsonify({"code": 200, "msg": _refresh_recommender_message("更新成功")})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"更新失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@admin_bp.route("/movie/toggle-status", methods=["POST"])
@admin_required
# 函数说明：处理「admin_toggle_movie_status」相关逻辑。
def admin_toggle_movie_status():
    """在后台管理页面切换电影上下架状态。"""
    data = request.get_json() or {}
    movie_id = data.get("movie_id")
    status = data.get("status")

    if movie_id is None or status is None:
        return jsonify({"code": 400, "msg": "参数不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE movie SET status = %s WHERE movie_id = %s", (status, movie_id))
        conn.commit()
        return jsonify({"code": 200, "msg": _refresh_recommender_message("操作成功")})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"操作失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@admin_bp.route("/movie/<int:movie_id>/watch-sources", methods=["GET"])
@admin_required
# 函数说明：处理「admin_get_movie_watch_sources」相关逻辑。
def admin_get_movie_watch_sources(movie_id):
    """返回后台维护使用的电影观看来源列表。"""
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            """
            SELECT id, movie_id, platform_name, platform_url, source_type,
                   note, sort_order, status, create_time, update_time
            FROM movie_watch_source
            WHERE movie_id = %s
            ORDER BY sort_order ASC, id ASC
            """,
            (movie_id,),
        )
        sources = cursor.fetchall()
        for item in sources:
            if item.get("create_time"):
                item["create_time"] = item["create_time"].strftime("%Y-%m-%d %H:%M:%S")
            if item.get("update_time"):
                item["update_time"] = item["update_time"].strftime("%Y-%m-%d %H:%M:%S")

        return jsonify({"code": 200, "msg": "获取成功", "data": sources})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@admin_bp.route("/movie/watch-source", methods=["POST"])
@admin_required
# 函数说明：处理「admin_save_movie_watch_source」相关逻辑。
def admin_save_movie_watch_source():
    """新增或更新电影观看来源。"""
    payload = _normalize_watch_source_payload(request.get_json() or {})
    error = _validate_watch_source_payload(payload)
    if error:
        return jsonify({"code": 400, "msg": error})

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT movie_id FROM movie WHERE movie_id = %s", (payload["movie_id"],))
        if not cursor.fetchone():
            return jsonify({"code": 404, "msg": "电影不存在"})

        if payload["id"]:
            cursor.execute(
                """
                UPDATE movie_watch_source
                SET platform_name = %s, platform_url = %s, source_type = %s,
                    note = %s, sort_order = %s, status = %s
                WHERE id = %s AND movie_id = %s
                """,
                (
                    payload["platform_name"],
                    payload["platform_url"],
                    payload["source_type"],
                    payload["note"],
                    payload["sort_order"],
                    payload["status"],
                    payload["id"],
                    payload["movie_id"],
                ),
            )
            if cursor.rowcount == 0:
                conn.rollback()
                return jsonify({"code": 404, "msg": "观看来源不存在"})
        else:
            cursor.execute(
                """
                INSERT INTO movie_watch_source (
                    movie_id, platform_name, platform_url, source_type,
                    note, sort_order, status
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    payload["movie_id"],
                    payload["platform_name"],
                    payload["platform_url"],
                    payload["source_type"],
                    payload["note"],
                    payload["sort_order"],
                    payload["status"],
                ),
            )

        conn.commit()
        return jsonify({"code": 200, "msg": "保存成功"})
    except pymysql.err.IntegrityError:
        conn.rollback()
        return jsonify({"code": 400, "msg": "该电影已存在相同平台和链接"})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"保存失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@admin_bp.route("/movie/watch-source/<int:source_id>", methods=["DELETE"])
@admin_required
# 函数说明：处理「admin_delete_movie_watch_source」相关逻辑。
def admin_delete_movie_watch_source(source_id):
    """删除一条电影观看来源。"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM movie_watch_source WHERE id = %s", (source_id,))
        conn.commit()
        return jsonify({"code": 200, "msg": "删除成功"})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"删除失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@admin_bp.route("/users", methods=["GET"])
@admin_required
# 函数说明：处理「admin_get_users」相关逻辑。
def admin_get_users():
    """返回管理员用户列表所需的分页用户数据。"""
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))
    keyword = request.args.get("keyword", "")
    role_filter = request.args.get("role", "all")
    status_filter = request.args.get("status", "all")

    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        where_clauses = []
        params = []
        if keyword:
            where_clauses.append("(username LIKE %s OR nickname LIKE %s)")
            params.extend([f"%{keyword}%", f"%{keyword}%"])
        if role_filter in {"0", "1"}:
            where_clauses.append("role = %s")
            params.append(int(role_filter))
        if status_filter in {"0", "1"}:
            where_clauses.append("status = %s")
            params.append(int(status_filter))

        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"

        cursor.execute(f"SELECT COUNT(*) AS total FROM user WHERE {where_sql}", params)
        total = cursor.fetchone()["total"]

        cursor.execute(
            f"""
            SELECT user_id, username, nickname, email, role, status, create_time
            FROM user
            WHERE {where_sql}
            ORDER BY user_id
            LIMIT %s OFFSET %s
            """,
            params + [page_size, offset],
        )
        users = cursor.fetchall()
        for user in users:
            if user.get("create_time"):
                user["create_time"] = user["create_time"].strftime("%Y-%m-%d %H:%M:%S")

        return jsonify(
            {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "list": users,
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


@admin_bp.route("/user/toggle-status", methods=["POST"])
@admin_required
# 函数说明：处理「admin_toggle_user_status」相关逻辑。
def admin_toggle_user_status():
    """启用或禁用用户账号。"""
    data = request.get_json() or {}
    admin_user_id = get_current_user()["user_id"]
    target_user_id = data.get("target_user_id")
    status = data.get("status")

    if target_user_id is None or status is None:
        return jsonify({"code": 400, "msg": "参数不能为空"})

    if str(admin_user_id) == str(target_user_id):
        return jsonify({"code": 400, "msg": "不能禁用自己"})

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE user SET status = %s WHERE user_id = %s", (status, target_user_id))
        conn.commit()
        return jsonify({"code": 200, "msg": "操作成功"})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"操作失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@admin_bp.route("/comments", methods=["GET"])
@admin_required
# 函数说明：处理「admin_get_comments」相关逻辑。
def admin_get_comments():
    """返回评论审核页面使用的分页评论数据。"""
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))
    comment_filter = request.args.get("filter", "all")

    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        where_clauses = []
        params = []
        if comment_filter == "pending":
            where_clauses.append("c.status = 2")
        elif comment_filter == "approved":
            where_clauses.append("c.status = 1")
        elif comment_filter == "hidden":
            where_clauses.append("c.status = 0")

        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"

        cursor.execute(
            f"""
            SELECT COUNT(*) AS total
            FROM movie_comment c
            JOIN movie m ON c.movie_id = m.movie_id
            WHERE {where_sql}
            """,
            params,
        )
        total = cursor.fetchone()["total"]

        cursor.execute(
            f"""
            SELECT c.id, c.content, c.status, c.create_time,
                   m.title AS movie_title, u.nickname
            FROM movie_comment c
            JOIN movie m ON c.movie_id = m.movie_id
            JOIN user u ON c.user_id = u.user_id
            WHERE {where_sql}
            ORDER BY c.create_time DESC
            LIMIT %s OFFSET %s
            """,
            params + [page_size, offset],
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


@admin_bp.route("/comment/toggle-status", methods=["POST"])
@admin_required
# 函数说明：处理「admin_toggle_comment_status」相关逻辑。
def admin_toggle_comment_status():
    """切换评论显示或隐藏状态。"""
    data = request.get_json() or {}
    comment_id = data.get("comment_id")
    status = data.get("status")

    if comment_id is None or status is None:
        return jsonify({"code": 400, "msg": "参数不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE movie_comment SET status = %s WHERE id = %s", (status, comment_id))
        conn.commit()
        status_msg = {0: "已隐藏", 1: "已通过并显示", 2: "已设为待审核"}.get(status, "操作成功")
        return jsonify({"code": 200, "msg": status_msg})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"操作失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@admin_bp.route("/comments/approve-pending", methods=["POST"])
@admin_required
# 函数说明：处理「admin_approve_pending_comments」相关逻辑。
def admin_approve_pending_comments():
    """Approve all comments currently waiting for review."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE movie_comment SET status = 1 WHERE status = 2")
        affected_count = cursor.rowcount
        conn.commit()
        return jsonify(
            {
                "code": 200,
                "msg": f"已通过 {affected_count} 条待审核评论",
                "data": {"affected_count": affected_count},
            }
        )
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"操作失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@admin_bp.route("/comment/<int:comment_id>", methods=["DELETE"])
@admin_required
# 函数说明：处理「admin_delete_comment」相关逻辑。
def admin_delete_comment(comment_id):
    """永久删除一条评论。"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM movie_comment WHERE id = %s", (comment_id,))
        conn.commit()
        return jsonify({"code": 200, "msg": "删除成功"})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"删除失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()
