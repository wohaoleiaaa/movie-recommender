"""文件说明：后端配置中心：统一加载环境变量并提供数据库、会话和运行配置。"""

"""后端运行配置集中定义。"""

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent


# 函数说明：加载「_load_local_env」相关逻辑。
def _load_local_env():
    """在不额外引入依赖的前提下，支持从项目根目录读取 .env。"""
    env_path = PROJECT_ROOT / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        if not key:
            continue

        os.environ.setdefault(key, value.strip().strip('"').strip("'"))


_load_local_env()


# 函数说明：处理「_get_int」相关逻辑。
def _get_int(name, default):
    """读取整数环境变量，缺失或格式错误时回退到默认值。"""
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


# 函数说明：处理「_get_bool」相关逻辑。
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
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "movie_recommender_db2"),
    "charset": "utf8mb4",
}

TMDB_API_KEY = os.getenv("TMDB_API_KEY", "").strip()

DEFAULT_ADMIN_PASSWORD = os.getenv("DEFAULT_ADMIN_PASSWORD", "ChangeMe123!")
DEFAULT_TEST_PASSWORD = os.getenv("DEFAULT_TEST_PASSWORD", "ChangeMe123!")

APP_SECRET_KEY = os.getenv("SECRET_KEY") or os.urandom(32).hex()

SESSION_CONFIG = {
    "SECRET_KEY": APP_SECRET_KEY,
    "SESSION_COOKIE_HTTPONLY": True,
    "SESSION_COOKIE_SAMESITE": "Lax",
    "SESSION_COOKIE_SECURE": _get_bool("SESSION_COOKIE_SECURE", False),
}


FLASK_RUN_CONFIG = {
    "host": os.getenv("FLASK_HOST", "0.0.0.0"),
    "port": _get_int("FLASK_PORT", 5000),
    "debug": _get_bool("FLASK_DEBUG", True),
}
