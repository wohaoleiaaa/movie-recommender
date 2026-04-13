"""认证与权限相关辅助方法。"""

from functools import wraps

from flask import jsonify, request

from db import get_db_connection


def admin_required(func):
    """保留原有管理员校验逻辑，只是从主入口文件中抽离出来。"""

    @wraps(func)
    def decorated(*args, **kwargs):
        user_id = request.args.get("user_id")
        if not user_id:
            data = request.get_json(silent=True) or {}
            user_id = data.get("user_id")

        if not user_id:
            return jsonify({"code": 401, "msg": "未登录"})

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT role FROM user WHERE user_id = %s", (user_id,))
            user = cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

        if not user or user[0] != 1:
            return jsonify({"code": 403, "msg": "无权限访问"})

        return func(*args, **kwargs)

    return decorated
