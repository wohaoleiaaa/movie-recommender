"""后端运行配置集中定义。"""

import os


def _get_int(name, default):
    """读取整数环境变量，缺失或格式错误时回退到默认值。"""
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _get_bool(name, default):
    """读取布尔型环境变量，只识别少量常见真值写法。"""
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": _get_int("DB_PORT", 3306),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", "123456"),
    "database": os.getenv("DB_NAME", "movie_recommender_db2"),
    "charset": "utf8mb4",
}

APP_SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")

SESSION_CONFIG = {
    "SECRET_KEY": APP_SECRET_KEY,
    "SESSION_COOKIE_HTTPONLY": True,
    "SESSION_COOKIE_SAMESITE": "Lax",
}


FLASK_RUN_CONFIG = {
    "host": os.getenv("FLASK_HOST", "0.0.0.0"),
    "port": _get_int("FLASK_PORT", 5000),
    "debug": _get_bool("FLASK_DEBUG", True),
}
