"""按业务模块组织的 Flask 蓝图集合。"""

from .admin_routes import admin_bp
from .interact_routes import interact_bp
from .movie_routes import movie_bp
from .recommend_routes import recommend_bp
from .user_routes import user_bp

REGISTERED_BLUEPRINTS = (
    (user_bp, "/api/user"),
    (movie_bp, "/api/movie"),
    (recommend_bp, "/api/recommend"),
    (interact_bp, "/api/interact"),
    (admin_bp, "/api/admin"),
)
