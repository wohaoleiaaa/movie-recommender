"""文件说明：数据库工具模块：提供 PyMySQL 连接和 SQLAlchemy 引擎。"""

"""后端各模块共享的数据库辅助方法。"""

import pymysql
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from config import DB_CONFIG

_sqlalchemy_engine = None


# 函数说明：获取「get_db_connection」相关逻辑。
def get_db_connection():
    """按项目默认配置创建一个新的 MySQL 连接。"""
    return pymysql.connect(**DB_CONFIG)


# 函数说明：获取「get_sqlalchemy_engine」相关逻辑。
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
            pool_pre_ping=True,
        )

    return _sqlalchemy_engine
 
