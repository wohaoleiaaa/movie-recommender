"""
app.py
"""
from flask import Flask, request, jsonify
from flask_cors import CORS
import pymysql
import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

# =========================
# 1. 初始化Flask应用
# =========================
app = Flask(__name__)
# 解决前后端跨域问题
CORS(app, supports_credentials=True)


# =========================
# 2. 数据库连接工具函数
# =========================
def get_db_connection():
    """创建并返回数据库连接"""
    conn = pymysql.connect(
        host='localhost',
        port=3306,
        user='root',
        password='123456',  # 👈 只改这里！换成你的MySQL密码
        database='movie_recommender_db',
        charset='utf8mb4'
    )
    return conn


# =========================
# 3. 推荐系统模型初始化（服务启动时只加载一次）
# =========================
print("正在初始化推荐模型...")

# 3.1 从数据库加载基础数据
conn = get_db_connection()
# 加载电影数据
movies = pd.read_sql("SELECT movie_id, title, genres FROM movie", conn)
# 加载评分数据
ratings = pd.read_sql("SELECT user_id, movie_id, rating FROM user_rating", conn)
conn.close()

# 3.2 初始化ItemCF
user_movie_matrix = ratings.pivot_table(
    index='user_id', columns='movie_id', values='rating'
).fillna(0)
item_sim_matrix = cosine_similarity(user_movie_matrix.T)
item_movie_id_to_idx = {mid: idx for idx, mid in enumerate(user_movie_matrix.columns)}

# 3.3 初始化SVD
n_components = 100
svd = TruncatedSVD(n_components=n_components, random_state=42)
user_features = svd.fit_transform(user_movie_matrix)
movie_features = svd.components_.T
svd_pred_df = pd.DataFrame(
    np.dot(user_features, movie_features.T),
    index=user_movie_matrix.index,
    columns=user_movie_matrix.columns
)

# 3.4 初始化基于内容的推荐
movies['content'] = movies['genres'].str.replace('|', ' ')
tfidf = TfidfVectorizer(stop_words='english')
tfidf_matrix = tfidf.fit_transform(movies['content'])
content_sim_matrix = cosine_similarity(tfidf_matrix, tfidf_matrix)
content_movie_id_to_idx = pd.Series(movies.index, index=movies['movie_id']).to_dict()

print("✅ 推荐模型初始化完成！")


# =========================
# 4. 混合推荐核心函数
# =========================
def hybrid_recommend(user_id, top_n=10):
    # 1. 获取用户评分数量，判断是否为新用户
    user_rating_count = len(ratings[ratings['user_id'] == user_id])

    # 2. 权重分配
    if user_rating_count < 5:
        w_itemcf = 0.1
        w_svd = 0.1
        w_content = 0.8
    else:
        w_itemcf = 0.4
        w_svd = 0.4
        w_content = 0.2

    # 3. 计算三个算法的得分
    # ItemCF得分
    s_itemcf = pd.Series(0.0, index=movies['movie_id'])
    if user_id in user_movie_matrix.index:
        user_ratings = user_movie_matrix.loc[user_id]
        watched = user_ratings[user_ratings > 0]
        scores = np.zeros(item_sim_matrix.shape[0])
        sim_sums = np.zeros(item_sim_matrix.shape[0])
        for mid, rating in watched.items():
            if mid in item_movie_id_to_idx:
                idx = item_movie_id_to_idx[mid]
                scores += item_sim_matrix[idx] * rating
                sim_sums += item_sim_matrix[idx]
        sim_sums[sim_sums == 0] = 1
        scores = scores / sim_sums
        s_itemcf = pd.Series(scores, index=user_movie_matrix.columns)
        s_itemcf = (s_itemcf - s_itemcf.min()) / (s_itemcf.max() - s_itemcf.min() + 1e-8)

    # SVD得分
    s_svd = pd.Series(0.0, index=movies['movie_id'])
    if user_id in svd_pred_df.index:
        s_svd = svd_pred_df.loc[user_id]
        s_svd = (s_svd - s_svd.min()) / (s_svd.max() - s_svd.min() + 1e-8)

    # 内容推荐得分
    s_content = pd.Series(0.0, index=movies['movie_id'])
    user_likes = ratings[(ratings['user_id'] == user_id) & (ratings['rating'] >= 4.0)]
    if len(user_likes) > 0:
        scores = np.zeros(len(movies))
        for _, row in user_likes.iterrows():
            mid = row['movie_id']
            rating = row['rating']
            if mid in content_movie_id_to_idx:
                idx = content_movie_id_to_idx[mid]
                scores += content_sim_matrix[idx] * rating
        s_content = pd.Series(scores, index=movies['movie_id'])
        if s_content.max() > 0:
            s_content = (s_content - s_content.min()) / (s_content.max() - s_content.min() + 1e-8)

    # 4. 加权融合
    final_scores = pd.Series(0.0, index=movies['movie_id'])
    for mid in movies['movie_id']:
        score = 0.0
        if mid in s_itemcf.index: score += s_itemcf[mid] * w_itemcf
        if mid in s_svd.index: score += s_svd[mid] * w_svd
        if mid in s_content.index: score += s_content[mid] * w_content
        final_scores[mid] = score

    # 5. 去掉已看电影，取Top N
    watched_mids = ratings[ratings['user_id'] == user_id]['movie_id'].tolist()
    final_scores = final_scores.drop(watched_mids)
    top_mids = final_scores.sort_values(ascending=False).head(top_n).index

    # 6. 返回电影详情
    result = movies[movies['movie_id'].isin(top_mids)].to_dict('records')
    return result


# =========================
# 5. API接口开发（对应毕设5大模块）
# =========================

# --------------------------
# 模块1：用户管理接口
# --------------------------
# 用户注册
@app.route('/api/user/register', methods=['POST'])
def user_register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    nickname = data.get('nickname', '新用户')

    if not username or not password:
        return jsonify({'code': 400, 'msg': '用户名和密码不能为空'})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    try:
        # 检查用户名是否已存在
        cursor.execute("SELECT user_id FROM user WHERE username = %s", (username,))
        if cursor.fetchone():
            return jsonify({'code': 400, 'msg': '用户名已存在'})

        # 插入新用户
        cursor.execute(
            "INSERT INTO user (username, password, nickname) VALUES (%s, %s, %s)",
            (username, password, nickname)
        )
        conn.commit()
        user_id = cursor.lastrowid
        return jsonify({
            'code': 200,
            'msg': '注册成功',
            'data': {'user_id': user_id, 'username': username, 'nickname': nickname}
        })
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'注册失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


# 用户登录
@app.route('/api/user/login', methods=['POST'])
def user_login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({'code': 400, 'msg': '用户名和密码不能为空'})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    try:
        cursor.execute(
            "SELECT user_id, username, nickname FROM user WHERE username = %s AND password = %s",
            (username, password)
        )
        user = cursor.fetchone()
        if user:
            return jsonify({'code': 200, 'msg': '登录成功', 'data': user})
        else:
            return jsonify({'code': 400, 'msg': '用户名或密码错误'})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'登录失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()

# 修改用户昵称
@app.route('/api/user/update-nickname', methods=['POST'])
def update_nickname():
    data = request.get_json()
    user_id = data.get('user_id')
    new_nickname = data.get('nickname')

    # 基础参数校验
    if not user_id or not new_nickname:
        return jsonify({'code': 400, 'msg': '用户ID和昵称不能为空'})
    if len(new_nickname) > 20 or len(new_nickname) < 1:
        return jsonify({'code': 400, 'msg': '昵称长度需在1-20个字符之间'})

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # 更新数据库的昵称和更新时间
        cursor.execute(
            "UPDATE user SET nickname = %s, update_time = NOW() WHERE user_id = %s",
            (new_nickname, user_id)
        )
        conn.commit()
        return jsonify({
            'code': 200,
            'msg': '昵称修改成功',
            'data': {'nickname': new_nickname}
        })
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'修改失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


# --------------------------
# 模块2：电影信息接口
# --------------------------
# 获取电影列表（分页+搜索）
@app.route('/api/movie/list', methods=['GET'])
def get_movie_list():
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 20))
    keyword = request.args.get('keyword', '')

    offset = (page - 1) * page_size
    conn = get_db_connection()
    # 强制使用字典游标，返回键值对格式
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    try:
        total = 0
        movie_list = []

        # 1. 先查总条数（加了空值判断）
        if keyword:
            count_sql = "SELECT COUNT(*) as total FROM movie WHERE title LIKE %s"
            cursor.execute(count_sql, (f'%{keyword}%',))
            count_result = cursor.fetchone()
            if count_result and 'total' in count_result:
                total = count_result['total']

            # 2. 再查分页数据
            sql = "SELECT movie_id, title, genres, release_date FROM movie WHERE title LIKE %s LIMIT %s OFFSET %s"
            cursor.execute(sql, (f'%{keyword}%', page_size, offset))
        else:
            count_sql = "SELECT COUNT(*) as total FROM movie"
            cursor.execute(count_sql)
            count_result = cursor.fetchone()
            if count_result and 'total' in count_result:
                total = count_result['total']

            # 2. 再查分页数据
            sql = "SELECT movie_id, title, genres, release_date FROM movie LIMIT %s OFFSET %s"
            cursor.execute(sql, (page_size, offset))

        # 3. 获取电影列表
        movie_list = cursor.fetchall()
        if not movie_list:
            movie_list = []

        return jsonify({
            'code': 200,
            'msg': '获取成功',
            'data': {
                'list': movie_list,
                'total': total,
                'page': page,
                'page_size': page_size
            }
        })
    except Exception as e:
        print(f"接口报错详情：{str(e)}")
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()

# 获取电影详情
@app.route('/api/movie/detail/<int:movie_id>', methods=['GET'])
def get_movie_detail(movie_id):
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    try:
        cursor.execute("SELECT * FROM movie WHERE movie_id = %s", (movie_id,))
        movie = cursor.fetchone()
        if movie:
            return jsonify({'code': 200, 'msg': '获取成功', 'data': movie})
        else:
            return jsonify({'code': 404, 'msg': '电影不存在'})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


# --------------------------
# 模块3：推荐核心接口
# --------------------------
# 获取个性化推荐
@app.route('/api/recommend/hybrid', methods=['GET'])
def get_hybrid_recommend():
    user_id = int(request.args.get('user_id'))
    top_n = int(request.args.get('top_n', 10))

    if not user_id:
        return jsonify({'code': 400, 'msg': '用户ID不能为空'})

    try:
        rec_result = hybrid_recommend(user_id=user_id, top_n=top_n)
        return jsonify({'code': 200, 'msg': '推荐成功', 'data': rec_result})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'推荐失败：{str(e)}'})


# --------------------------
# 模块4：交互反馈接口
# --------------------------
# 用户评分
@app.route('/api/interact/rate', methods=['POST'])
def user_rate_movie():
    data = request.get_json()
    user_id = data.get('user_id')
    movie_id = data.get('movie_id')
    rating = data.get('rating')

    if not user_id or not movie_id or not rating:
        return jsonify({'code': 400, 'msg': '参数不能为空'})

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # 插入或更新评分
        cursor.execute(
            "INSERT INTO user_rating (user_id, movie_id, rating) VALUES (%s, %s, %s) ON DUPLICATE KEY UPDATE rating = %s",
            (user_id, movie_id, rating, rating)
        )
        conn.commit()

        # 评分后刷新全局评分数据，更新推荐模型
        global ratings
        ratings = pd.read_sql("SELECT user_id, movie_id, rating FROM user_rating", conn)

        return jsonify({'code': 200, 'msg': '评分成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'评分失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


# =========================
# 6. 启动后端服务
# =========================
if __name__ == '__main__':
    # 启动服务，端口5000，debug模式开发用
    app.run(host='0.0.0.0', port=5000, debug=True)