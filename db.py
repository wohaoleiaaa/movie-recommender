"""文件说明：数据库工具模块：提供 PyMySQL 连接和 SQLAlchemy 引擎。

路由处理请求（增删改查） 用get_db_connection()，因为每次请求开一个连接，用完关掉
推荐引擎（大批量读数据） 用get_sqlalchemy_engine() 因为需要一次加载几万行到 DataFrame，用 pandas 读

后端各模块共享的数据库辅助方法。"""

import pymysql
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from config import DB_CONFIG

_sqlalchemy_engine = None


# 每一个 API 请求都会调用这个函数。
# 比如用户点"登录"，后端开一个连接 → 查 user 表 → 返回结果 → 关连接
def get_db_connection():
    """pymysql.connect() 负责和数据库建立连接。"""
    return pymysql.connect(**DB_CONFIG)


# 只有推荐引擎用它。
# 推荐引擎初始化时需要从数据库一口气加载所有电影和评分到 pandas DataFrame
def get_sqlalchemy_engine():
    """创建可复用的数据库引擎，供 pandas.read_sql 使用。"""
    global _sqlalchemy_engine

    if _sqlalchemy_engine is None:
        _sqlalchemy_engine = create_engine(
            URL.create(
                "mysql+pymysql",
                username=DB_CONFIG["user"],
                password=DB_CONFIG["password"],
                host=DB_CONFIG["host"],
                port=DB_CONFIG["port"],
                database=DB_CONFIG["database"],
                query={"charset": DB_CONFIG["charset"]},
            ),
            # 如果程序和数据库之间的网络断过（比如 MySQL 重启了），连接可能"假活着"。
            # 设了这个选项，SQLAlchemy 每次执行 SQL 前先发一个 SELECT 1 探一下连接是否真实有效，无效就自动重连
            pool_pre_ping=True,
        )

    return _sqlalchemy_engine
 
