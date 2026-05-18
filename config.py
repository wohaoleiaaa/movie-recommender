"""文件说明：后端配置中心：
统一加载环境变量并提供数据库、会话和运行配置。

后端运行配置集中定义。"""

import os # 读环境变量
from pathlib import Path # 处理文件路径

# 当前文件的路径 → 取上级目录 = 项目根目录。
PROJECT_ROOT = Path(__file__).resolve().parent

# 实现.env解析器（前面的_表示私有，模块内部使用的私有函数）
def _load_local_env():
    """在不额外引入依赖的前提下，支持从项目根目录读取 .env。"""
    env_path = PROJECT_ROOT / ".env" # 拼接出 e:\study\movie_recommender\.env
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


# 环境变量读出来永远是字符串
# 防御性编程——假设输入可能不可靠，永远给一个可用的默认值
def _get_int(name, default):

    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


# 函数说明：处理「_get_bool」相关逻辑。
def _get_bool(name, default):
    """读取布尔型环境变量，只识别少量常见真值写法。"""
    value = os.getenv(name) # 读环境变量
    if value is None:
        return default
    # 把读到的字符串先去空格、转小写，然后看它在不在这四个值里
    return value.strip().lower() in {"1", "true", "yes", "on"}

# 后续db.py连接数据库时直接用这个字典
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": _get_int("DB_PORT", 3306),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "movie_recommender_db2"),
    "charset": "utf8mb4",
}

# 去掉api密钥前后空格换行符
TMDB_API_KEY = os.getenv("TMDB_API_KEY", "").strip()

# 重置数据库用到的默认账号和密码
DEFAULT_ADMIN_PASSWORD = os.getenv("DEFAULT_ADMIN_PASSWORD", "ChangeMe123!")
# DEFAULT_TEST_PASSWORD = os.getenv("DEFAULT_TEST_PASSWORD", "ChangeMe123!")

# 用 SECRET_KEY 给 Cookie 加了一个防伪签名，在.env里有
APP_SECRET_KEY = os.getenv("SECRET_KEY") or os.urandom(32).hex()

# 控制登录 Cookie 的安全行为
SESSION_CONFIG = {
    "SECRET_KEY": APP_SECRET_KEY,
    "SESSION_COOKIE_HTTPONLY": True,
    "SESSION_COOKIE_SAMESITE": "Lax",
    "SESSION_COOKIE_SECURE": _get_bool("SESSION_COOKIE_SECURE", False),
}

# 控制Flask启动
FLASK_RUN_CONFIG = {
    "host": os.getenv("FLASK_HOST", "0.0.0.0"),
    "port": _get_int("FLASK_PORT", 5000),
    "debug": _get_bool("FLASK_DEBUG", True),
}
