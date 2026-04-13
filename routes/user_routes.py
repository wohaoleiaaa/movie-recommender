"""用户模块相关接口。"""

from flask import Blueprint, jsonify, request
import pymysql
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db_connection


user_bp = Blueprint("user", __name__)


@user_bp.route("/register", methods=["POST"])
def user_register():
    """注册新用户。"""
    data = request.get_json() or {}
    username = data.get("username")
    password = data.get("password")
    nickname = data.get("nickname", "新用户")

    if not username or not password:
        return jsonify({"code": 400, "msg": "用户名和密码不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT user_id FROM user WHERE username = %s", (username,))
        if cursor.fetchone():
            return jsonify({"code": 400, "msg": "用户名已存在"})

        cursor.execute(
            "INSERT INTO user (username, password, nickname) VALUES (%s, %s, %s)",
            (username, generate_password_hash(password), nickname),
        )
        conn.commit()
        return jsonify(
            {
                "code": 200,
                "msg": "注册成功",
                "data": {
                    "user_id": cursor.lastrowid,
                    "username": username,
                    "nickname": nickname,
                },
            }
        )
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"注册失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@user_bp.route("/login", methods=["POST"])
def user_login():
    """登录并返回前端使用的用户信息。"""
    data = request.get_json() or {}
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"code": 400, "msg": "用户名和密码不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            """
            SELECT user_id, username, nickname, role, password, status, create_time
            FROM user
            WHERE username = %s
            """,
            (username,),
        )
        user = cursor.fetchone()

        if not user:
            return jsonify({"code": 400, "msg": "用户名或密码错误"})

        if user["status"] == 0:
            return jsonify({"code": 403, "msg": "您的账号已被禁用，请联系管理员"})

        if not check_password_hash(user["password"], password):
            return jsonify({"code": 400, "msg": "用户名或密码错误"})

        del user["password"]
        del user["status"]
        if user.get("create_time"):
            user["create_time"] = user["create_time"].strftime("%Y-%m-%d %H:%M:%S")

        return jsonify({"code": 200, "msg": "登录成功", "data": user})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"登录失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@user_bp.route("/update-nickname", methods=["POST"])
def update_nickname():
    """修改前端界面显示的昵称。"""
    data = request.get_json() or {}
    user_id = data.get("user_id")
    new_nickname = data.get("nickname")

    if not user_id or not new_nickname:
        return jsonify({"code": 400, "msg": "参数不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE user SET nickname = %s WHERE user_id = %s",
            (new_nickname, user_id),
        )
        conn.commit()
        return jsonify({"code": 200, "msg": "修改成功", "data": {"nickname": new_nickname}})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"修改失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@user_bp.route("/change-password", methods=["POST"])
def change_password():
    """校验旧密码后修改用户密码。"""
    data = request.get_json() or {}
    user_id = data.get("user_id")
    old_password = data.get("old_password")
    new_password = data.get("new_password")

    if not all([user_id, old_password, new_password]):
        return jsonify({"code": 400, "msg": "参数不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT password FROM user WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        if not user or not check_password_hash(user["password"], old_password):
            return jsonify({"code": 400, "msg": "原密码错误"})

        cursor.execute(
            "UPDATE user SET password = %s WHERE user_id = %s",
            (generate_password_hash(new_password), user_id),
        )
        conn.commit()
        return jsonify({"code": 200, "msg": "密码修改成功"})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"修改失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@user_bp.route("/stats", methods=["GET"])
def get_user_stats():
    """返回用户中心页面所需的统计数据。"""
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"code": 400, "msg": "用户ID不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT COUNT(*) AS count FROM user_rating WHERE user_id = %s", (user_id,))
        rating_count = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) AS count FROM user_favorite WHERE user_id = %s", (user_id,))
        favorite_count = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) AS count FROM movie_comment WHERE user_id = %s", (user_id,))
        comment_count = cursor.fetchone()["count"]

        cursor.execute(
            "SELECT COUNT(DISTINCT movie_id) AS count FROM user_history WHERE user_id = %s",
            (user_id,),
        )
        history_count = cursor.fetchone()["count"]

        return jsonify(
            {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "rating_count": rating_count,
                    "favorite_count": favorite_count,
                    "comment_count": comment_count,
                    "history_count": history_count,
                },
            }
        )
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()
