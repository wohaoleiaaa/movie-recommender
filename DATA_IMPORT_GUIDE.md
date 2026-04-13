# 🎬 电影推荐系统 - 数据替换指南

## 📋 前置准备

### 1. 注册TMDB账号获取API Key

1. 访问 [https://www.themoviedb.org/signup](https://www.themoviedb.org/signup) 注册账号
2. 登录后进入 [设置页面](https://www.themoviedb.org/settings/api)
3. 点击"创建"申请API密钥（选择"Developer"）
4. 填写基本信息后即可获得API Key（通常几分钟内审核通过）

### 2. 安装依赖

```bash
pip install requests pymysql python-dotenv
```

---

## 🚀 快速开始

### 方式一：使用环境变量（推荐）

1. **复制配置文件**
```bash
cp .env.example .env
```

2. **编辑 `.env` 文件，填入你的TMDB API Key**
```env
TMDB_API_KEY=你的真实API_Key
DB_PASSWORD=你的MySQL密码
```

3. **运行导入脚本**
```bash
python import_tmdb_movies.py
```

### 方式二：直接修改脚本

如果不想配置环境变量，可以直接修改 `import_tmdb_movies.py` 第16行：

```python
TMDB_API_KEY = '你的真实API_Key'  # 替换这里
DB_CONFIG['password'] = '你的MySQL密码'  # 第25行
```

然后运行：
```bash
python import_tmdb_movies.py
```

---

## ⚙️ 配置说明

### 导入参数调整

在 `import_tmdb_movies.py` 中可以调整以下参数：

```python
TOTAL_PAGES = 15      # 获取多少页电影（每页20部），默认300部
REQUEST_DELAY = 0.3   # 请求间隔（秒），避免被TMDB限流
```

**建议值：**
- 测试用：`TOTAL_PAGES = 5` （约100部电影，快速验证）
- 正式用：`TOTAL_PAGES = 15-25` （300-500部电影）
- 大量数据：`TOTAL_PAGES = 50+` （1000+部电影，耗时较长）

---

## 📊 导入过程

脚本会自动执行以下步骤：

1. ✅ 清空现有电影数据（保留管理员账户）
2. ✅ 重新创建管理员账户（admin / 123456）
3. ✅ 从TMDB获取热门电影列表
4. ✅ 逐个获取电影详细信息（中文标题、海报、简介等）
5. ✅ 导入到MySQL数据库
6. ✅ 显示统计信息

**预计耗时：**
- 100部电影：约2-3分钟
- 300部电影：约8-10分钟
- 500部电影：约15-20分钟

---

## 🔍 验证数据

导入完成后，可以在MySQL中检查：

```sql
USE movie_recommender_db2;

-- 查看电影总数
SELECT COUNT(*) as total FROM movie;

-- 查看示例数据
SELECT movie_id, title, genres, release_date, poster_url 
FROM movie 
LIMIT 5;

-- 检查是否有海报
SELECT COUNT(*) as with_poster 
FROM movie 
WHERE poster_url IS NOT NULL;

-- 查看平均评分分布
SELECT 
    CASE 
        WHEN avg_rating >= 8 THEN '优秀(8+)'
        WHEN avg_rating >= 6 THEN '良好(6-8)'
        WHEN avg_rating >= 4 THEN '一般(4-6)'
        ELSE '较差(<4)'
    END as rating_level,
    COUNT(*) as count
FROM movie
GROUP BY rating_level;
```

---

## 🎯 启动系统

### 1. 启动后端

```bash
python app.py
```

访问 http://127.0.0.1:5000 确认后端正常运行

### 2. 启动前端

```bash
cd movie-recommender-front
npm run serve
```

访问 http://localhost:8080 查看前端界面

### 3. 登录测试

- **管理员账号**: admin / 123456
- **普通用户**: 需要自行注册

---

## ❓ 常见问题

### Q1: 提示 "API Key无效"
**A:** 检查是否正确复制了API Key，确保没有多余空格

### Q2: 导入速度很慢
**A:** 这是正常的，TMDB限制了请求频率。可以适当增加 `REQUEST_DELAY`

### Q3: 部分电影导入失败
**A:** 可能是网络问题或该电影暂无中文数据，脚本会自动跳过

### Q4: 海报图片无法显示
**A:** TMDB的海报URL需要翻墙才能访问，或者使用国内CDN代理

### Q5: 想重新导入
**A:** 直接再次运行脚本即可，会自动清空旧数据

### Q6: 想保留部分原数据
**A:** 修改脚本中的 `clear_database()` 函数，注释掉不想清空的表

---

## 🌟 数据特点

导入的TMDB数据包含：

- ✅ **真实电影信息**：来自全球最大电影数据库
- ✅ **中文支持**：标题、简介均为简体中文
- ✅ **高清海报**：500px宽度的高质量海报
- ✅ **完整元数据**：导演、演员、类型、上映年份
- ✅ **评分系统**：基于全球用户投票的平均分
- ✅ **热门优先**：默认导入当前最受欢迎的电影

---

## 📝 注意事项

1. **网络要求**：需要能访问TMDB API（一般不需要翻墙）
2. **海报访问**：TMDB图片服务器在国内可能访问较慢
3. **数据量**：建议先导入100-300部测试，确认无误后再扩大
4. **API限制**：免费版TMDB API每秒最多4次请求
5. **版权说明**：TMDB数据可用于个人学习和非商业项目

---

## 🔄 定期更新

可以设置定时任务自动更新电影数据：

```python
# 使用APScheduler
from apscheduler.schedulers.background import BackgroundScheduler

scheduler = BackgroundScheduler()
scheduler.add_job(import_movies, 'cron', day='1', hour='3')  # 每月1号凌晨3点
scheduler.start()
```

---

## 💡 进阶优化

### 1. 添加更多电影类型

修改 `get_popular_movies()` 为其他分类：

```python
# 获取最高评分电影
url = f"{TMDB_BASE_URL}/movie/top_rated"

# 获取即将上映
url = f"{TMDB_BASE_URL}/movie/upcoming"

# 按类型筛选
url = f"{TMDB_BASE_URL}/discover/movie"
params['with_genres'] = '28'  # 动作片
```

### 2. 添加预告片链接

```python
videos = tmdb_data.get('videos', {}).get('results', [])
trailer = next((v for v in videos if v['type'] == 'Trailer'), None)
if trailer:
    youtube_url = f"https://www.youtube.com/watch?v={trailer['key']}"
```

### 3. 添加相似电影

```python
similar = requests.get(
    f"{TMDB_BASE_URL}/movie/{movie_id}/similar",
    params={'api_key': TMDB_API_KEY, 'language': 'zh-CN'}
).json()
```

---

## 📞 技术支持

如遇到问题，可以：
1. 检查TMDB API文档：https://developers.themoviedb.org/3
2. 查看脚本输出的错误信息
3. 确认网络连接正常
4. 验证MySQL服务是否运行

---

**祝你使用愉快！🎉**
