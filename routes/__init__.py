"""文件说明：路由注册模块：集中维护所有业务蓝图及其 URL 前缀。"""

"""按业务模块组织的 Flask 蓝图集合。"""

from .admin_routes import admin_bp
from .interact_routes import interact_bp
from .movie_routes import movie_bp
from .ranking_routes import ranking_bp
from .recommend_routes import recommend_bp
from .user_routes import user_bp

REGISTERED_BLUEPRINTS = (
    (user_bp, "/api/user"),
    (movie_bp, "/api/movie"),
    (ranking_bp, "/api/ranking"),
    (recommend_bp, "/api/recommend"),
    (interact_bp, "/api/interact"),
    (admin_bp, "/api/admin"),
)
