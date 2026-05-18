"""文件说明：用户模块接口：处理注册、登录、个人资料与偏好设置。"""

"""User-related routes."""

from datetime import datetime
import re # 正则表达式

from flask import Blueprint, jsonify, request, session # 框架
import pymysql # MySQL驱动
from werkzeug.security import check_password_hash, generate_password_hash # 密码加密

from db import get_db_connection
from utils.auth import get_current_user, login_required
from utils.preference import (
    normalize_era_preference,
    normalize_onboarding_completed,
    normalize_preferred_genres,
    serialize_user_preference,
)

"""创建了一个空盒子，名字叫 "user"。等待往里装路由的容器。"""
user_bp = Blueprint("user", __name__)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# 把数据库的用户数据整理成前端要的格式，只返回需要的字段，时间类型传化为字符串
def _serialize_user(user):
    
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


# 验证密码正确性。将数据库旧的明文密码升级为哈希密码
def _verify_and_upgrade_password(cursor, conn, user, password):
    
    stored_password = user["password"]

    try:
        if check_password_hash(stored_password, password):
            return True
    except ValueError:
        pass

    if stored_password != password:
        return False

    hashed_password = generate_password_hash(password) # 明文密码转为哈希密码
    cursor.execute(
        "UPDATE user SET password = %s WHERE user_id = %s", # 更新数据库
        (hashed_password, user["user_id"]),
    )
    conn.commit() #提交，真正写入数据库
    user["password"] = hashed_password
    return True


# 查看用户偏好表是否存在，参数 cursor 是数据库游标（执行 SQL 的工具）
def _user_preference_table_exists(cursor):

    cursor.execute("SHOW TABLES LIKE 'user_preference'")
    return cursor.fetchone() is not None #取第一行结果


# 按照用户id查看用户偏好
def _fetch_user_preference_row(cursor, user_id):
    
    if not _user_preference_table_exists(cursor): # 调用上一个函数没有偏好表就置空，避免查表时出错
        return None

    cursor.execute(
        """
        SELECT user_id, preferred_genres, era_preference, onboarding_completed,
               create_time, update_time
        FROM user_preference
        WHERE user_id = %s
        """,
        (user_id,), # 参数化sql，更安全，元组与上方的占位符一一对应（%s）
    )
    return cursor.fetchone()

# 注册/登录/退出，这是路由装饰器。表示这个函数处理 POST /register。
# 加上前缀后是 POST /api/user/register
# .route() 是蓝图上的一个方法，把函数登记到蓝图里，然后原封不动还给你
# 它的作用就是往这个盒子里挂一个路由。
# 它接收两个参数：
# "/register"	路径。这条路由的 URL 地址
# methods=["POST"]	只接受 POST 请求
@user_bp.route("/register", methods=["POST"])

def user_register():
    """注册一个新用户"""
    data = request.get_json() or {}
    username = data.get("username")
    password = data.get("password")
    nickname = data.get("nickname", "新用户")

    if not username or not password:
        return jsonify({"code": 400, "msg": "用户名和密码不能为空"})

    conn = get_db_connection() # 创建数据库连接
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    """
    cursor游标
    conn.cursor创建游标对象(专门用来执行 SQL、拿查询结果的工具)
    pymysql.cursors.DictCursor 告诉 PyMySQL,查询结果别用默认元组，改成字典
    execute执行sql
    conn.commit()提交事务
    jsonify()，Flask 把 Python 字典/列表转换成 HTTP JSON 响应对象的方法
    """

    try:
        cursor.execute("SELECT user_id FROM user WHERE username = %s", (username,))
        if cursor.fetchone():
            return jsonify({"code": 400, "msg": "用户名已存在"})

        cursor.execute(
            "INSERT INTO user (username, password, nickname) VALUES (%s, %s, %s)",
            (username, generate_password_hash(password), nickname),
        )
        conn.commit()
        """
        lastrowid 是“当前连接最近一次 INSERT 生成的自增主键值”。
        用途：注册成功后立即知道新用户 ID。
        """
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
        conn.rollback() # 事务回滚。撤销当前事务里未提交的修改，防止写了一半的脏数据
        return jsonify({"code": 500, "msg": f"注册失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close() # cursor依赖conn 先关游标再关连接

"""
登录函数：
接受用户名密码 
-> 去数据库找用户 
-> 校验密码 
-> 通过就把用户ID记到 Session（登录态）
-> 返回“登录成功”和用户信息。
"""
@user_bp.route("/login", methods=["POST"])

def user_login():

    data = request.get_json() or {} # 把 HTTP 请求体里的 JSON 解析成 Python 字典
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"code": 400, "msg": "用户名和密码不能为空"})

    conn = get_db_connection() # 连接数据库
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

        if not user: # 查不到
            return jsonify({"code": 400, "msg": "用户名或密码错误"})

        if user["status"] == 0: # 状态为0
            return jsonify({"code": 403, "msg": "您的账号已被禁用，请联系管理员"})

        if not _verify_and_upgrade_password(cursor, conn, user, password): # 调用封装函数验证密码
            return jsonify({"code": 400, "msg": "用户名或密码错误"})
        """写入session，建立登录态"""
        session.clear() # 先清理旧会话，降低会话污染风险
        session["user_id"] = user["user_id"] # 把当前登录用户ID保存到服务端会话中，后续接口通过 Session 判断“你是谁”

        """_serialize_user(user) 做字段整理和时间格式化。"""
        return jsonify({"code": 200, "msg": "登录成功", "data": _serialize_user(user)})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"登录失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()

"""退出账号"""
@user_bp.route("/logout", methods=["POST"])

def user_logout():
    session.clear() #删除当前会话（session）中的所有键值，销毁该用户在本次会话中的认证状态 
    return jsonify({"code": 200, "msg": "退出成功"})


@user_bp.route("/me", methods=["GET"])
@login_required # 认证拦截器，用户的状态必须是正常，不能是没有登录或者被禁用
# 从当前请求上下文里拿已认证用户对象
def get_current_user_profile():
# _serialize_user() 做输出标准化（字段筛选/时间格式化），避免直接把数据库原始对象暴露给前端
    return jsonify({"code": 200, "msg": "获取成功",
                    "data": _serialize_user(get_current_user())})

"""
如果直接返回preference_row，会有 4 个问题：
可能是 None，前端要到处判空。
字段值可能脏（大小写、分隔符、非法值）。
缺少前端易用字段（如列表形式、布尔标记）。
不同接口返回格式不一致，前端逻辑会很乱。
"""
@user_bp.route("/preference", methods=["GET"])
@login_required
# 读取当前登录用户的偏好设置
def get_user_preference():
    # 从“当前登录用户对象”里取 user_id
    user_id = get_current_user()["user_id"]

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        preference_row = _fetch_user_preference_row(cursor, user_id)
        return jsonify(
            {
                "code": 200,
                "msg": "获取成功",
                "data": serialize_user_preference(preference_row), # 清洗和标准化
            }
        )
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()

"""
这是一个“当前用户偏好的 upsert 接口（创建或更新）”，
并且实现了“部分更新（partial update）+ 数据归一化（normalization）”。
"""
@user_bp.route("/preference", methods=["POST"])
@login_required

def save_user_preference():
    """从当前登录用户对象(dict)里取 user_id"""
    user_id = get_current_user()["user_id"]
    data = request.get_json() or {}

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    try:
        if not _user_preference_table_exists(cursor):
            return jsonify({"code": 500, "msg": "user_preference 表不存在，请先执行建表 SQL"})

        existing_row = _fetch_user_preference_row(cursor, user_id) or {}
        
        preferred_genres = normalize_preferred_genres( # 统一格式化
            data.get("preferred_genres", existing_row.get("preferred_genres", ""))
        )
        """era_preference年代偏好"""
        era_preference = normalize_era_preference(
            data.get("era_preference", existing_row.get("era_preference", "all"))
        )
        """onboarding_completed是否完成首次偏好引导"""
        if "onboarding_completed" in data:
            onboarding_completed = normalize_onboarding_completed(data.get("onboarding_completed"))
        else:
            onboarding_completed = normalize_onboarding_completed(
                existing_row.get("onboarding_completed", 0)
            )

        cursor.execute(
            """
            INSERT INTO user_preference (user_id, preferred_genres, era_preference, onboarding_completed)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                preferred_genres = VALUES(preferred_genres),
                era_preference = VALUES(era_preference),
                onboarding_completed = VALUES(onboarding_completed),
                update_time = CURRENT_TIMESTAMP
            """,
            (user_id, preferred_genres, era_preference, onboarding_completed),
        )
        conn.commit()

        saved_row = _fetch_user_preference_row(cursor, user_id)
        return jsonify(
            {
                "code": 200,
                "msg": "保存成功",
                "data": serialize_user_preference(saved_row),
            }
        )
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"保存失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@user_bp.route("/update-nickname", methods=["POST"])
@login_required
# 更新昵称
def update_nickname():

    data = request.get_json() or {}
    current_user = get_current_user()
    update_fields = [] #  一个列表，存 "哪一列要改"
    update_values = [] # 存改成什么值
    response_data = {} # 返回给前端看的，告诉它改完后的结果

    if "nickname" in data:
        new_nickname = str(data.get("nickname") or "").strip()
        if not new_nickname:
            return jsonify({"code": 400, "msg": "昵称不能为空"})
        update_fields.append("nickname = %s")
        update_values.append(new_nickname)
        response_data["nickname"] = new_nickname
 
    if "email" in data:
        raw_email = data.get("email")
        email_value = str(raw_email or "").strip()
        normalized_email = email_value or None
        if normalized_email and not EMAIL_PATTERN.match(normalized_email):
            return jsonify({"code": 400, "msg": "邮箱格式不正确"})
        update_fields.append("email = %s")
        update_values.append(normalized_email)
        response_data["email"] = normalized_email

    if not update_fields:
        return jsonify({"code": 400, "msg": "缺少可更新字段"})

    update_values.append(current_user["user_id"])

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        sql = f"UPDATE user SET {', '.join(update_fields)} WHERE user_id = %s"
        cursor.execute(sql, tuple(update_values))

        conn.commit()

        return jsonify({"code": 200, "msg": "修改成功", "data": response_data})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"修改失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@user_bp.route("/change-password", methods=["POST"])
@login_required
# 修改密码
def change_password():

    data = request.get_json() or {}
    old_password = str(data.get("old_password") or "")
    new_password = str(data.get("new_password") or "")
    current_user = get_current_user()

    if not all([old_password, new_password]):
        return jsonify({"code": 400, "msg": "参数不能为空"})

    if old_password == new_password:
        return jsonify({"code": 400, "msg": "新密码不能和旧密码相同"})

    if len(new_password) < 6:
        return jsonify({"code": 400, "msg": "新密码长度至少 6 位"})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT user_id, password FROM user WHERE user_id = %s", (current_user["user_id"],))
        user = cursor.fetchone()
        if not user or not _verify_and_upgrade_password(cursor, conn, user, old_password):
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
# 统计用户的评分，收藏，评论，浏览次数
def get_user_stats():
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
