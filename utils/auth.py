"""文件说明：认证与鉴权工具：封装登录校验、管理员校验与当前用户解析。"""

"""认证与权限相关辅助方法。"""

from functools import wraps # 装饰器的辅助工具，作用是复制函数的名字

import pymysql
from flask import g, jsonify, session

from db import get_db_connection


# 查看当前登录用户的状态（正常，禁用，没有登录）
def _load_current_user():
    # g 是 Flask 提供的一个空盒子。每个请求拥有自己独立的 g
    # 作用：在同一个请求里临时存点东西
    if hasattr(g, "_current_user_loaded"): # 检查一个对象身上有没有某个属性
        return g.current_user # 有就返回之前的结果

    # 没有查过就得查
    g._current_user_loaded = True # 操作前就置为已调用，再次调用这个函数就会返回第一次调用的结果
    g.current_user = None
    # 从 Session 里读 user_id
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


# 返回当前登录用户名，被禁用或者没有登录返回none
def get_current_user():
    user = _load_current_user()
    if not user or user.get("status") == 0:
        return None
    return user


# 统一返回未登录或登录失效响应
def _unauthorized_response():
    return jsonify({"code": 401, "msg": "未登录或登录已失效"}), 401


# 统一返回账号被禁用响应
# 被封禁的用户还带着有效的 Cookie。
# 如果只返回 403 而不清 Session，下次请求时 Cookie 还在，
# _load_current_user() 又查出 status=0，
# 又返回 403——每次都要走一遍查库流程。
def _disabled_response():
    session.clear()
    return jsonify({"code": 403, "msg": "您的账号已被禁用，请联系管理员"}), 403

"""
app.py 刚启动，import 到 user_routes.py
user_routes.py 里有：
@login_required
def stats():
    ...
这个 @login_required 触发 → login_required(stats) 被调用
如果写在外面：
   user = _load_current_user()  # 启动时就执行！
   这时候有什么请求吗？没有。有 Cookie 吗？没有。
   session 里什么都没有 → 永远返回 None
   → 启动时就报错了，程序起不来

写在里面（decorated） → 这行代码只在请求进来时执行：
 启动时：
   @login_required 触发 → login_required(stats) 被调用
   decorated 函数被创建，但里面代码没执行——只是定义了一下
   → 启动成功

 后来，浏览器发了请求：
   Flask 调用 decorated()
   → 里面 user = _load_current_user() 被真正执行
   → 这时有 Cookie，能读到 user_id
   → 正常检查
"""
# 要求请求必须具有有效的服务端登录态
def login_required(func):

    @wraps(func) # 保持原来的函数名

    def decorated(*args, **kwargs):
        user = _load_current_user()
        if not user:
            return _unauthorized_response()
        if user.get("status") == 0:
            return _disabled_response()
        return func(*args, **kwargs)

    return decorated


# 只有管理员有权限访问
def admin_required(func):

    @wraps(func)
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
