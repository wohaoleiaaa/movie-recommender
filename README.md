# Movie Recommender — 电影推荐系统

一个全栈电影推荐平台，基于 Flask + Vue 3 构建，集成多种推荐算法（内容推荐、协同过滤、SVD 矩阵分解）并提供个性化偏好调节。

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | Flask 3.0 |
| 前端框架 | Vue 3 + Element Plus |
| 数据库 | MySQL (PyMySQL + SQLAlchemy) |
| 推荐算法 | scikit-learn (TF-IDF, TruncatedSVD, Cosine Similarity) |
| 数据处理 | pandas + numpy |

## 项目结构

```
movie_recommender/
├── app.py                    # Flask 应用入口（工厂模式）
├── config.py                 # 配置中心（环境变量、数据库、会话）
├── db.py                     # 数据库连接工具
├── requirements.txt          # Python 依赖
├── init_db.sql               # 数据库初始化脚本
├── import_tmdb_movies.py     # TMDB 电影数据导入脚本
├── evaluate.py               # 推荐算法离线评估
├── recommenders/
│   └── engine.py             # 推荐引擎核心（4 种算法）
├── routes/
│   ├── user_routes.py        # 用户注册登录、偏好管理
│   ├── movie_routes.py       # 电影列表、详情、分类
│   ├── recommend_routes.py   # 推荐接口（混合/内容/ItemCF/SVD）
│   ├── interact_routes.py    # 评分、收藏、评论、浏览记录
│   ├── ranking_routes.py     # 排行榜（热门/评分/收藏/浏览）
│   └── admin_routes.py       # 管理后台
├── utils/
│   ├── auth.py               # 登录验证装饰器
│   └── preference.py         # 用户偏好归一化
└── movie-recommender-front/  # Vue 3 前端项目
    └── src/
        ├── views/            # 8 个页面视图
        ├── components/       # 可复用组件
        ├── router/           # 路由配置（含鉴权守卫）
        └── utils/            # Axios 实例、认证工具
```

## 推荐算法

系统实现了 **4 种推荐策略**，以混合推荐为核心：

| 算法 | 原理 | 权重 |
|------|------|------|
| **Content-Based** | 对电影特征（类型 ×3 + 导演 ×2 + 演员 + 简介）做 TF-IDF 向量化，计算余弦相似度 | 冷用户 0.8 / 热用户 0.2 |
| **ItemCF** | 基于用户-电影评分矩阵的转置计算物品间余弦相似度 | 冷用户 0.1 / 热用户 0.4 |
| **SVD** | 使用 TruncatedSVD 对评分矩阵降维重构，预测用户对未评分电影的喜好 | 冷用户 0.1 / 热用户 0.4 |
| **Hybrid** | 以上三种加权融合，根据用户活跃度动态调整权重 | 最终推荐策略 |

### 冷启动与反馈信号

- 评分 >= 7 分（权重 1.0）、收藏（权重 0.8）、最近浏览记录（线性衰减 0.5 → 0.3）
- 三路信号聚合成种子权重，驱动内容推荐
- 无历史用户自动降级为热度推荐：`0.6 × log1p(评分数) + 0.4 × 平均评分`

### 个性化调节

- **类型偏好**：匹配用户偏好类型，每命中一个 +12% 系数（上限 36%）
- **年代偏好**：偏好"新片"则 5 年内电影 ×1.22，老片 ×0.9；偏好"老片"则相反

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 16+
- MySQL 8.0+

### 1. 克隆项目

```bash
git clone <repo-url>
cd movie_recommender
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，填入数据库连接信息和 TMDB API Key：

```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=movie_recommender_db2
TMDB_API_KEY=your_tmdb_api_key
APP_SECRET_KEY=your_secret_key
```

### 3. 初始化数据库

```bash
mysql -u root -p < init_db.sql
```

### 4. 导入电影数据（可选）

```bash
python import_tmdb_movies.py
```

该脚本从 TMDB 拉取热门电影和按年份筛选的电影数据，支持交互式选择导入年份。

### 5. 启动后端

```bash
pip install -r requirements.txt
python app.py
```

后端默认运行在 `http://0.0.0.0:5000`。

### 6. 启动前端

```bash
cd movie-recommender-front
yarn install
yarn serve
```

前端开发服务器运行在 `http://localhost:8080`，`/api` 请求自动代理到后端。

### 7. 访问系统

打开浏览器访问 `http://localhost:8080`。

默认账号：
- 管理员：`admin` / `ChangeMe123!`
- 普通用户：`test` / `ChangeMe123!`

## API 概览

| 模块 | 前缀 | 主要接口 |
|------|------|----------|
| 用户 | `/api/user` | 注册、登录、登出、个人资料、偏好设置 |
| 电影 | `/api/movie` | 列表、详情、分类、TMDB 观看渠道 |
| 推荐 | `/api/recommend` | 混合推荐、内容推荐、ItemCF、SVD、相似电影 |
| 互动 | `/api/interact` | 评分、收藏、评论、浏览记录 |
| 排行榜 | `/api/ranking` | 热门榜、评分榜、收藏榜、浏览榜 |
| 管理 | `/api/admin` | 仪表盘、电影/用户/评论 CRUD |

## 离线评估

运行推荐算法评估脚本，输出各算法的 Precision@5、Recall@5、Hit Rate@5：

```bash
python evaluate.py
```

评估使用 10 个测试用户，5 次随机采样取均值，对 Content、ItemCF、SVD、Hybrid 四种算法进行对比。

## 数据库表结构

| 表名 | 说明 |
|------|------|
| `user` | 用户账户（角色：0=普通用户，1=管理员） |
| `user_preference` | 用户偏好（类型、年代） |
| `movie` | 电影信息（标题、类型、导演、演员、简介、海报） |
| `user_rating` | 用户评分（0.5-10.0） |
| `user_favorite` | 用户收藏 |
| `movie_comment` | 电影评论 |
| `user_history` | 浏览历史 |
| `movie_watch_source` | 观看渠道链接 |
