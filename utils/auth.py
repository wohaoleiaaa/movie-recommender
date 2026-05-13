"""文件说明：认证与鉴权工具：封装登录校验、管理员校验与当前用户解析。"""

"""认证与权限相关辅助方法。"""

from functools import wraps

import pymysql
from flask import g, jsonify, session

from db import get_db_connection


# 函数说明：加载「_load_current_user」相关逻辑。
def _load_current_user():
    """从服务端会话中解析当前用户，并按请求缓存。"""
    if hasattr(g, "_current_user_loaded"):
        return g.current_user

    g._current_user_loaded = True
    g.current_user = None

    user_id = session.get("user_id")
    if not user_id:
        return None

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            """
            SELECT user_id, username, nickname, email, avatar, role, status, create_time
            FROM user
            WHERE user_id = %s
            """,
            (user_id,),
        )
        user = cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

    if not user:
        session.clear()
        return None

    if user["status"] == 0:
        g.current_user = {"user_id": user["user_id"], "status": 0}
        return g.current_user

    g.current_user = user
    return g.current_user


# 函数说明：获取「get_current_user」相关逻辑。
def get_current_user():
    """返回当前登录用户，不存在则返回 None。"""
    user = _load_current_user()
    if not user or user.get("status") == 0:
        return None
    return user


# 函数说明：处理「_unauthorized_response」相关逻辑。
def _unauthorized_response():
    """统一返回未登录或登录失效响应。"""
    return jsonify({"code": 401, "msg": "未登录或登录已失效"}), 401


# 函数说明：处理「_disabled_response」相关逻辑。
def _disabled_response():
    """统一返回账号被禁用响应。"""
    session.clear()
    return jsonify({"code": 403, "msg": "您的账号已被禁用，请联系管理员"}), 403


# 函数说明：处理「login_required」相关逻辑。
def login_required(func):
    """要求请求必须具有有效的服务端登录态。"""

    @wraps(func)
    # 函数说明：处理「decorated」相关逻辑。
    def decorated(*args, **kwargs):
        user = _load_current_user()
        if not user:
            return _unauthorized_response()
        if user.get("status") == 0:
            return _disabled_response()
        return func(*args, **kwargs)

    return decorated


# 函数说明：处理「admin_required」相关逻辑。
def admin_required(func):
    """要求请求必须来自当前已登录管理员。"""

    @wraps(func)
    # 函数说明：处理「decorated」相关逻辑。
    def decorated(*args, **kwargs):
        user = _load_current_user()
        if not user:
            return _unauthorized_response()
        if user.get("status") == 0:
            return _disabled_response()
        if user["role"] != 1:
            return jsonify({"code": 403, "msg": "无权限访问"}), 403
        return func(*args, **kwargs)

    return decorated
