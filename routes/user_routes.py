"""用户模块相关接口。"""

from datetime import datetime

from flask import Blueprint, jsonify, request, session
import pymysql
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db_connection
from utils.auth import get_current_user, login_required


user_bp = Blueprint("user", __name__)


def _serialize_user(user):
    """统一整理返回给前端的用户信息。"""
    serialized = {
        "user_id": user["user_id"],
        "username": user["username"],
        "nickname": user.get("nickname"),
        "email": user.get("email"),
        "avatar": user.get("avatar"),
        "role": user["role"],
        "create_time": user.get("create_time"),
    }
    if isinstance(serialized["create_time"], datetime):
        serialized["create_time"] = serialized["create_time"].strftime("%Y-%m-%d %H:%M:%S")
    return serialized


def _verify_and_upgrade_password(cursor, conn, user, password):
    """兼容旧的明文初始化账号，并在成功登录后升级为哈希。"""
    stored_password = user["password"]

    try:
        if check_password_hash(stored_password, password):
            return True
    except ValueError:
        pass

    if stored_password != password:
        return False

    hashed_password = generate_password_hash(password)
    cursor.execute(
        "UPDATE user SET password = %s WHERE user_id = %s",
        (hashed_password, user["user_id"]),
    )
    conn.commit()
    user["password"] = hashed_password
    return True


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
    """登录并建立服务端会话。"""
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
            SELECT user_id, username, nickname, email, avatar, role, password, status, create_time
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

        if not _verify_and_upgrade_password(cursor, conn, user, password):
            return jsonify({"code": 400, "msg": "用户名或密码错误"})

        session.clear()
        session["user_id"] = user["user_id"]

        return jsonify({"code": 200, "msg": "登录成功", "data": _serialize_user(user)})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"登录失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@user_bp.route("/logout", methods=["POST"])
def user_logout():
    """清理当前会话，注销登录。"""
    session.clear()
    return jsonify({"code": 200, "msg": "退出成功"})


@user_bp.route("/me", methods=["GET"])
@login_required
def get_current_user_profile():
    """返回当前登录用户的最新信息。"""
    return jsonify({"code": 200, "msg": "获取成功", "data": _serialize_user(get_current_user())})


@user_bp.route("/update-nickname", methods=["POST"])
@login_required
def update_nickname():
    """修改前端界面显示的昵称。"""
    data = request.get_json() or {}
    new_nickname = data.get("nickname")
    current_user = get_current_user()

    if not new_nickname:
        return jsonify({"code": 400, "msg": "参数不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE user SET nickname = %s WHERE user_id = %s",
            (new_nickname, current_user["user_id"]),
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
@login_required
def change_password():
    """校验旧密码后修改用户密码。"""
    data = request.get_json() or {}
    old_password = data.get("old_password")
    new_password = data.get("new_password")
    current_user = get_current_user()

    if not all([old_password, new_password]):
        return jsonify({"code": 400, "msg": "参数不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT password FROM user WHERE user_id = %s", (current_user["user_id"],))
        user = cursor.fetchone()
        if not user or not check_password_hash(user["password"], old_password):
            return jsonify({"code": 400, "msg": "原密码错误"})

        cursor.execute(
            "UPDATE user SET password = %s WHERE user_id = %s",
            (generate_password_hash(new_password), current_user["user_id"]),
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
@login_required
def get_user_stats():
    """返回用户中心页面所需的统计数据。"""
    user_id = get_current_user()["user_id"]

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
