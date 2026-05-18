"""文件说明：后端启动入口：创建 Flask 应用、注册路由并初始化推荐引擎。"""

"""电影推荐系统后端启动入口。

现在这个入口文件只负责三件事：

1. 创建 Flask 应用
2. 注册各业务蓝图
3. 启动时初始化推荐引擎
"""

from flask import Flask
from flask_cors import CORS # 处理跨域问题

from config import FLASK_RUN_CONFIG, SESSION_CONFIG
from recommenders.engine import initialize_recommender # 启动时初始化推荐引擎
from routes import REGISTERED_BLUEPRINTS # 6个蓝图的注册清单


# 函数说明：创建「create_app」相关逻辑。
def create_app():
    """创建并配置应用实例。"""
    app = Flask(__name__) # 创建应用实例
    app.config.update(SESSION_CONFIG)  # 注入 Session/Cookie 安全配置
    # 前端跑在 localhost:8080，
    # 后端跑在 localhost:5000。
    # 端口不同，浏览器认为这是"两个不同网站"。
    # 浏览器默认禁止一个网站向另一个网站发请求。
    #CORS 就是告诉浏览器："5000 端口的后端允许 8080 端口的前端访问我。"
    CORS(app, supports_credentials=True)  # 允许跨域请求并携带登录凭据（Cookie）

    # 按业务模块注册路由，让入口文件保持简洁。
    for blueprint, url_prefix in REGISTERED_BLUEPRINTS:
        app.register_blueprint(blueprint, url_prefix=url_prefix)

    return app


app = create_app()
initialize_recommender()


if __name__ == "__main__":
    app.run(**FLASK_RUN_CONFIG)
