"""
app.py - 电影推荐系统后端API
功能模块：用户管理、电影信息、推荐核心、交互反馈、数据管理
"""
from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import pymysql
import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from datetime import datetime

# =========================
# 1. 初始化Flask应用
# =========================
app = Flask(__name__)
CORS(app, supports_credentials=True)


# =========================
# 2. 数据库连接工具函数
# =========================
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '123456',  # 请修改为你的MySQL密码
    'database': 'movie_recommender_db2',
    'charset': 'utf8mb4'
}


def get_db_connection():
    """创建并返回数据库连接"""
    return pymysql.connect(**DB_CONFIG)


# =========================
# 3. 推荐系统模型初始化
# =========================
print("正在初始化推荐模型...")

# 3.1 从数据库加载基础数据
conn = get_db_connection()
movies = pd.read_sql("SELECT movie_id, title, genres FROM movie", conn)
ratings = pd.read_sql("SELECT user_id, movie_id, rating FROM user_rating", conn)
tags = pd.read_sql("SELECT user_id, movie_id, tag FROM movie_tag", conn) if pd.read_sql("SHOW TABLES LIKE 'movie_tag'", conn).shape[0] > 0 else pd.DataFrame(columns=['user_id', 'movie_id', 'tag'])
conn.close()

# 3.2 初始化ItemCF
if len(ratings) > 0:
    user_movie_matrix = ratings.pivot_table(
        index='user_id', columns='movie_id', values='rating'
    ).fillna(0)
    item_sim_matrix = cosine_similarity(user_movie_matrix.T)
    item_movie_id_to_idx = {mid: idx for idx, mid in enumerate(user_movie_matrix.columns)}
else:
    user_movie_matrix = pd.DataFrame()
    item_sim_matrix = np.array([])
    item_movie_id_to_idx = {}

# 3.3 初始化SVD
if len(ratings) > 0 and user_movie_matrix.shape[1] > 0:
    n_components = min(100, user_movie_matrix.shape[1] - 1, user_movie_matrix.shape[0] - 1)
    if n_components > 0:
        svd = TruncatedSVD(n_components=n_components, random_state=42)
        user_features = svd.fit_transform(user_movie_matrix)
        movie_features = svd.components_.T
        svd_pred_df = pd.DataFrame(
            np.dot(user_features, movie_features.T),
            index=user_movie_matrix.index,
            columns=user_movie_matrix.columns
        )
    else:
        svd_pred_df = pd.DataFrame()
else:
    svd_pred_df = pd.DataFrame()

# 3.4 初始化基于内容的推荐
if len(movies) > 0:
    movies['content'] = movies['genres'].fillna('').str.replace('|', ' ', regex=False)
    tfidf = TfidfVectorizer(stop_words='english')
    tfidf_matrix = tfidf.fit_transform(movies['content'])
    content_sim_matrix = cosine_similarity(tfidf_matrix, tfidf_matrix)
    content_movie_id_to_idx = pd.Series(movies.index, index=movies['movie_id']).to_dict()
else:
    content_sim_matrix = np.array([])
    content_movie_id_to_idx = {}

print("✅ 推荐模型初始化完成！")


# =========================
# 4. 混合推荐核心函数
# =========================
def hybrid_recommend(user_id, top_n=10):
    """混合推荐算法：ItemCF + SVD + 基于内容"""
    global ratings
    
    # 1. 获取用户评分数量，判断是否为新用户
    user_rating_count = len(ratings[ratings['user_id'] == user_id])

    # 2. 权重分配（冷启动策略）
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
    if user_id in user_movie_matrix.index and len(item_sim_matrix) > 0:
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
        if s_itemcf.max() > s_itemcf.min():
            s_itemcf = (s_itemcf - s_itemcf.min()) / (s_itemcf.max() - s_itemcf.min() + 1e-8)

    # SVD得分
    s_svd = pd.Series(0.0, index=movies['movie_id'])
    if user_id in svd_pred_df.index:
        s_svd = svd_pred_df.loc[user_id]
        if s_svd.max() > s_svd.min():
            s_svd = (s_svd - s_svd.min()) / (s_svd.max() - s_svd.min() + 1e-8)

    # 内容推荐得分
    s_content = pd.Series(0.0, index=movies['movie_id'])
    user_likes = ratings[(ratings['user_id'] == user_id) & (ratings['rating'] >= 4.0)]
    if len(user_likes) > 0 and len(content_sim_matrix) > 0:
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
    final_scores = final_scores.drop(watched_mids, errors='ignore')
    top_mids = final_scores.sort_values(ascending=False).head(top_n).index.tolist()

    return top_mids


def refresh_ratings():
    """刷新所有推荐模型数据（评分、矩阵、相似度等）"""
    global ratings, user_movie_matrix, item_sim_matrix, item_movie_id_to_idx
    global svd_pred_df, svd
    
    print("🔄 正在刷新推荐模型数据...")
    
    conn = get_db_connection()
    try:
        # 1. 重新加载评分数据
        ratings = pd.read_sql("SELECT user_id, movie_id, rating FROM user_rating", conn)
        
        if len(ratings) > 0:
            # 2. 重建用户-电影评分矩阵
            user_movie_matrix = ratings.pivot_table(
                index='user_id', columns='movie_id', values='rating'
            ).fillna(0)
            
            # 3. 重新计算ItemCF相似度矩阵
            item_sim_matrix = cosine_similarity(user_movie_matrix.T)
            item_movie_id_to_idx = {mid: idx for idx, mid in enumerate(user_movie_matrix.columns)}
            
            # 4. 重新训练SVD模型
            n_components = min(100, user_movie_matrix.shape[1] - 1, user_movie_matrix.shape[0] - 1)
            if n_components > 0:
                svd = TruncatedSVD(n_components=n_components, random_state=42)
                user_features = svd.fit_transform(user_movie_matrix)
                movie_features = svd.components_.T
                svd_pred_df = pd.DataFrame(
                    np.dot(user_features, movie_features.T),
                    index=user_movie_matrix.index,
                    columns=user_movie_matrix.columns
                )
            else:
                svd_pred_df = pd.DataFrame()
        else:
            user_movie_matrix = pd.DataFrame()
            item_sim_matrix = np.array([])
            item_movie_id_to_idx = {}
            svd_pred_df = pd.DataFrame()
        
        print("✅ 推荐模型数据刷新完成！")
    except Exception as e:
        print(f"❌ 刷新推荐模型失败：{str(e)}")
    finally:
        conn.close()


# =========================
# 5. API接口：用户管理模块
# =========================
@app.route('/api/user/register', methods=['POST'])
def user_register():
    """用户注册"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    nickname = data.get('nickname', '新用户')

    if not username or not password:
        return jsonify({'code': 400, 'msg': '用户名和密码不能为空'})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    try:
        cursor.execute("SELECT user_id FROM user WHERE username = %s", (username,))
        if cursor.fetchone():
            return jsonify({'code': 400, 'msg': '用户名已存在'})

        cursor.execute(
            "INSERT INTO user (username, password, nickname) VALUES (%s, %s, %s)",
            (username, generate_password_hash(password), nickname)
        )
        conn.commit()
        user_id = cursor.lastrowid
        return jsonify({
            'code': 200, 'msg': '注册成功',
            'data': {'user_id': user_id, 'username': username, 'nickname': nickname}
        })
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'注册失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/user/login', methods=['POST'])
def user_login():
    """用户登录"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({'code': 400, 'msg': '用户名和密码不能为空'})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    try:
        cursor.execute(
            "SELECT user_id, username, nickname, role, password, status, create_time FROM user WHERE username = %s",
            (username,)
        )
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'code': 400, 'msg': '用户名或密码错误'})
        
        # 检查用户是否被禁用
        if user['status'] == 0:
            return jsonify({'code': 403, 'msg': '您的账号已被禁用，请联系管理员'})
        
        if check_password_hash(user['password'], password):
            # 移除password字段，不返回给前端
            del user['password']
            del user['status']  # 不返回status字段
            if user.get('create_time'):
                user['create_time'] = user['create_time'].strftime('%Y-%m-%d %H:%M:%S')
            return jsonify({'code': 200, 'msg': '登录成功', 'data': user})
        else:
            return jsonify({'code': 400, 'msg': '用户名或密码错误'})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'登录失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/user/update-nickname', methods=['POST'])
def update_nickname():
    """修改昵称"""
    data = request.get_json()
    user_id = data.get('user_id')
    new_nickname = data.get('nickname')

    if not user_id or not new_nickname:
        return jsonify({'code': 400 , 'msg': '参数不能为空'})

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE user SET nickname = %s WHERE user_id = %s",
            (new_nickname, user_id)
        )
        conn.commit()
        return jsonify({'code': 200, 'msg': '修改成功', 'data': {'nickname': new_nickname}})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'修改失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/user/change-password', methods=['POST'])
def change_password():
    """修改密码"""
    data = request.get_json()
    user_id = data.get('user_id')
    old_password = data.get('old_password')
    new_password = data.get('new_password')

    if not all([user_id, old_password, new_password]):
        return jsonify({'code': 400, 'msg': '参数不能为空'})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT password FROM user WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        if not user or not check_password_hash(user['password'], old_password):
            return jsonify({'code': 400, 'msg': '原密码错误'})

        cursor.execute("UPDATE user SET password = %s WHERE user_id = %s", (generate_password_hash(new_password), user_id))
        conn.commit()
        return jsonify({'code': 200, 'msg': '密码修改成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'修改失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/user/stats', methods=['GET'])
def get_user_stats():
    """获取用户统计信息"""
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({'code': 400, 'msg': '用户ID不能为空'})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        # 评分数量
        cursor.execute("SELECT COUNT(*) as count FROM user_rating WHERE user_id = %s", (user_id,))
        rating_count = cursor.fetchone()['count']
        
        # 收藏数量
        cursor.execute("SELECT COUNT(*) as count FROM user_favorite WHERE user_id = %s", (user_id,))
        favorite_count = cursor.fetchone()['count']
        
        # 评论数量
        cursor.execute("SELECT COUNT(*) as count FROM movie_comment WHERE user_id = %s", (user_id,))
        comment_count = cursor.fetchone()['count']
        
        # 浏览数量
        cursor.execute("SELECT COUNT(DISTINCT movie_id) as count FROM user_history WHERE user_id = %s", (user_id,))
        history_count = cursor.fetchone()['count']

        return jsonify({
            'code': 200, 'msg': '获取成功',
            'data': {
                'rating_count': rating_count,
                'favorite_count': favorite_count,
                'comment_count': comment_count,
                'history_count': history_count
            }
        })
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


# =========================
# 6. API接口：电影信息模块
# =========================
@app.route('/api/movie/list', methods=['GET'])
def get_movie_list():
    """获取电影列表（支持分页、搜索、类型筛选）"""
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 20))
    keyword = request.args.get('keyword', '')
    genre = request.args.get('genre', '')

    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    try:
        # 构建查询条件
        where_clauses = ["status = 1"]
        params = []
        
        if keyword:
            where_clauses.append("title LIKE %s")
            params.append(f'%{keyword}%')
        if genre:
            where_clauses.append("genres LIKE %s")
            params.append(f'%{genre}%')
        
        where_sql = " AND ".join(where_clauses)
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM movie WHERE {where_sql}"
        cursor.execute(count_sql, params)
        total = cursor.fetchone()['total']
        
        # 查询列表
        list_sql = f"""
            SELECT movie_id, title, genres, release_date, director, actors, 
                   poster_url, avg_rating, rating_count, view_count, favorite_count
            FROM movie 
            WHERE {where_sql}
            ORDER BY movie_id
            LIMIT %s OFFSET %s
        """
        cursor.execute(list_sql, params + [page_size, offset])
        movie_list = cursor.fetchall()

        return jsonify({
            'code': 200, 'msg': '获取成功',
            'data': {'list': movie_list, 'total': total, 'page': page, 'page_size': page_size}
        })
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/movie/detail/<int:movie_id>', methods=['GET'])
def get_movie_detail(movie_id):
    """获取电影详情"""
    user_id = request.args.get('user_id')
    
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    try:
        cursor.execute("SELECT * FROM movie WHERE movie_id = %s", (movie_id,))
        movie = cursor.fetchone()
        if not movie:
            return jsonify({'code': 404, 'msg': '电影不存在'})
        
        # 处理时间格式
        if movie.get('create_time'):
            movie['create_time'] = movie['create_time'].strftime('%Y-%m-%d %H:%M:%S')
        if movie.get('update_time'):
            movie['update_time'] = movie['update_time'].strftime('%Y-%m-%d %H:%M:%S')
        
        # 获取用户对该电影的评分和收藏状态
        movie['user_rating'] = None
        movie['is_favorite'] = False
        if user_id:
            cursor.execute(
                "SELECT rating FROM user_rating WHERE user_id = %s AND movie_id = %s",
                (user_id, movie_id)
            )
            rating = cursor.fetchone()
            if rating:
                movie['user_rating'] = float(rating['rating'])
            
            cursor.execute(
                "SELECT id FROM user_favorite WHERE user_id = %s AND movie_id = %s",
                (user_id, movie_id)
            )
            movie['is_favorite'] = cursor.fetchone() is not None
        
        # 增加浏览次数
        cursor.execute("UPDATE movie SET view_count = view_count + 1 WHERE movie_id = %s", (movie_id,))
        conn.commit()
        
        return jsonify({'code': 200, 'msg': '获取成功', 'data': movie})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/movie/genres', methods=['GET'])
def get_genres():
    """获取所有电影类型"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT DISTINCT genres FROM movie WHERE genres IS NOT NULL")
        results = cursor.fetchall()
        genres_set = set()
        for row in results:
            if row[0]:
                for genre in row[0].split('|'):
                    genres_set.add(genre.strip())
        return jsonify({'code': 200, 'msg': '获取成功', 'data': sorted(list(genres_set))})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/movie/update', methods=['POST'])
def update_movie():
    """更新电影信息（管理员）"""
    data = request.get_json()
    movie_id = data.get('movie_id')
    
    if not movie_id:
        return jsonify({'code': 400, 'msg': '电影ID不能为空'})
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        update_fields = []
        params = []
        for field in ['title', 'genres', 'release_date', 'director', 'actors', 'description', 'poster_url', 'status']:
            if field in data:
                update_fields.append(f"{field} = %s")
                params.append(data[field])
        
        if not update_fields:
            return jsonify({'code': 400, 'msg': '没有要更新的字段'})
        
        params.append(movie_id)
        sql = f"UPDATE movie SET {', '.join(update_fields)} WHERE movie_id = %s"
        cursor.execute(sql, params)
        conn.commit()
        return jsonify({'code': 200, 'msg': '更新成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'更新失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


# =========================
# 7. API接口：推荐核心模块
# =========================
@app.route('/api/recommend/hybrid', methods=['GET'])
def get_hybrid_recommend():
    """获取混合推荐结果"""
    user_id = request.args.get('user_id', type=int)
    top_n = request.args.get('top_n', 10, type=int)

    if not user_id:
        return jsonify({'code': 400, 'msg': '用户ID不能为空'})

    try:
        # 检查用户是否有评分记录（冷启动判断）
        user_rating_count = len(ratings[ratings['user_id'] == user_id])
        
        if user_rating_count == 0:
            # 完全新用户，返回热门推荐
            return get_hot_recommend()
        
        top_mids = hybrid_recommend(user_id=user_id, top_n=top_n)
        
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        
        if top_mids:
            format_strings = ','.join(['%s'] * len(top_mids))
            cursor.execute(
                f"SELECT movie_id, title, genres, release_date, poster_url, avg_rating FROM movie WHERE movie_id IN ({format_strings})",
                top_mids
            )
            rec_movies = cursor.fetchall()
            # 保持推荐顺序
            rec_movies_dict = {m['movie_id']: m for m in rec_movies}
            rec_result = [rec_movies_dict[mid] for mid in top_mids if mid in rec_movies_dict]
        else:
            rec_result = []
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'code': 200, 'msg': '推荐成功',
            'data': rec_result,
            'is_cold_start': user_rating_count < 5
        })
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'推荐失败：{str(e)}'})


@app.route('/api/recommend/hot', methods=['GET'])
def get_hot_recommend():
    """获取热门推荐（冷启动策略）"""
    top_n = request.args.get('top_n', 10, type=int)
    
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        # 按评分人数和平均评分综合排序
        cursor.execute("""
            SELECT movie_id, title, genres, release_date, poster_url, avg_rating, rating_count
            FROM movie 
            WHERE status = 1 AND rating_count > 0
            ORDER BY rating_count DESC, avg_rating DESC
            LIMIT %s
        """, (top_n,))
        movies = cursor.fetchall()
        return jsonify({'code': 200, 'msg': '获取成功', 'data': movies})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/recommend/by-genre', methods=['GET'])
def get_genre_recommend():
    """按类型推荐"""
    genre = request.args.get('genre', '')
    top_n = request.args.get('top_n', 10, type=int)
    
    if not genre:
        return jsonify({'code': 400, 'msg': '类型不能为空'})
    
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("""
            SELECT movie_id, title, genres, release_date, poster_url, avg_rating
            FROM movie 
            WHERE status = 1 AND genres LIKE %s
            ORDER BY avg_rating DESC, rating_count DESC
            LIMIT %s
        """, (f'%{genre}%', top_n))
        movies = cursor.fetchall()
        return jsonify({'code': 200, 'msg': '获取成功', 'data': movies})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/recommend/similar/<int:movie_id>', methods=['GET'])
def get_similar_movies(movie_id):
    """获取相似电影推荐"""
    top_n = request.args.get('top_n', 6, type=int)
    
    try:
        if movie_id not in content_movie_id_to_idx:
            return jsonify({'code': 404, 'msg': '电影不存在'})
        
        idx = content_movie_id_to_idx[movie_id]
        sim_scores = list(enumerate(content_sim_matrix[idx]))
        sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
        sim_scores = sim_scores[1:top_n+1]  # 排除自己
        
        similar_movie_ids = [movies.iloc[i[0]]['movie_id'] for i in sim_scores]
        
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        format_strings = ','.join(['%s'] * len(similar_movie_ids))
        cursor.execute(
            f"SELECT movie_id, title, genres, poster_url, avg_rating FROM movie WHERE movie_id IN ({format_strings})",
            similar_movie_ids
        )
        similar_movies = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return jsonify({'code': 200, 'msg': '获取成功', 'data': similar_movies})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})


@app.route('/api/recommend/content', methods=['GET'])
def get_content_recommend():
    """基于内容的推荐"""
    user_id = request.args.get('user_id', type=int)
    top_n = request.args.get('top_n', 10, type=int)
    
    if not user_id:
        return jsonify({'code': 400, 'msg': '用户ID不能为空'})
    
    try:
        # 获取用户喜欢的电影（评分>=4）
        user_likes = ratings[(ratings['user_id'] == user_id) & (ratings['rating'] >= 4.0)]
        
        if len(user_likes) == 0:
            # 新用户，返回热门推荐
            return get_hot_recommend()
        
        # 计算内容相似度得分
        scores = np.zeros(len(movies))
        for _, row in user_likes.iterrows():
            mid = row['movie_id']
            rating = row['rating']
            if mid in content_movie_id_to_idx:
                idx = content_movie_id_to_idx[mid]
                scores += content_sim_matrix[idx] * rating
        
        # 排序并获取Top-N
        movie_scores = list(enumerate(scores))
        movie_scores = sorted(movie_scores, key=lambda x: x[1], reverse=True)
        
        # 获取用户已看过的电影
        watched_movies = ratings[ratings['user_id'] == user_id]['movie_id'].tolist()
        
        # 过滤已看电影
        recommend_ids = []
        for idx, score in movie_scores:
            mid = movies.iloc[idx]['movie_id']
            if mid not in watched_movies and score > 0:
                recommend_ids.append(mid)
            if len(recommend_ids) >= top_n:
                break
        
        # 获取电影详情
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        if recommend_ids:
            format_strings = ','.join(['%s'] * len(recommend_ids))
            cursor.execute(
                f"SELECT movie_id, title, genres, poster_url, avg_rating FROM movie WHERE movie_id IN ({format_strings})",
                recommend_ids
            )
            rec_movies = cursor.fetchall()
        else:
            rec_movies = []
        cursor.close()
        conn.close()
        
        return jsonify({'code': 200, 'msg': '推荐成功', 'data': rec_movies})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'推荐失败：{str(e)}'})


@app.route('/api/recommend/collaborative', methods=['GET'])
def get_collaborative_recommend():
    """协同过滤推荐（基于ItemCF）"""
    user_id = request.args.get('user_id', type=int)
    top_n = request.args.get('top_n', 10, type=int)
    
    if not user_id:
        return jsonify({'code': 400, 'msg': '用户ID不能为空'})
    
    try:
        if user_id not in user_movie_matrix.index or len(item_sim_matrix) == 0:
            return get_hot_recommend()
        
        # 计算ItemCF得分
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
        
        # 排序
        movie_scores = list(enumerate(scores))
        movie_scores = sorted(movie_scores, key=lambda x: x[1], reverse=True)
        
        # 过滤已看电影
        watched_movies = ratings[ratings['user_id'] == user_id]['movie_id'].tolist()
        recommend_ids = []
        for idx, score in movie_scores:
            mid = user_movie_matrix.columns[idx]
            if mid not in watched_movies and score > 0:
                recommend_ids.append(mid)
            if len(recommend_ids) >= top_n:
                break
        
        # 获取电影详情
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        if recommend_ids:
            format_strings = ','.join(['%s'] * len(recommend_ids))
            cursor.execute(
                f"SELECT movie_id, title, genres, poster_url, avg_rating FROM movie WHERE movie_id IN ({format_strings})",
                recommend_ids
            )
            rec_movies = cursor.fetchall()
        else:
            rec_movies = []
        cursor.close()
        conn.close()
        
        return jsonify({'code': 200, 'msg': '推荐成功', 'data': rec_movies})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'推荐失败：{str(e)}'})


@app.route('/api/recommend/svd', methods=['GET'])
def get_svd_recommend():
    """SVD推荐"""
    user_id = request.args.get('user_id', type=int)
    top_n = request.args.get('top_n', 10, type=int)
    
    if not user_id:
        return jsonify({'code': 400, 'msg': '用户ID不能为空'})
    
    try:
        if len(svd_pred_df) == 0 or user_id not in svd_pred_df.index:
            return get_hot_recommend()
        
        # 获取预测评分
        user_preds = svd_pred_df.loc[user_id]
        
        # 过滤已看电影
        watched_movies = ratings[ratings['user_id'] == user_id]['movie_id'].tolist()
        user_preds = user_preds.drop(watched_movies, errors='ignore')
        
        # 取Top-N
        top_preds = user_preds.sort_values(ascending=False).head(top_n)
        top_movie_ids = top_preds.index.tolist()
        
        # 获取电影详情
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        if top_movie_ids:
            format_strings = ','.join(['%s'] * len(top_movie_ids))
            cursor.execute(
                f"SELECT movie_id, title, genres, poster_url, avg_rating FROM movie WHERE movie_id IN ({format_strings})",
                top_movie_ids
            )
            rec_movies = cursor.fetchall()
            # 添加预测评分到结果中
            for movie in rec_movies:
                movie['predict_score'] = float(top_preds[movie['movie_id']])
        else:
            rec_movies = []
        cursor.close()
        conn.close()
        
        return jsonify({'code': 200, 'msg': '推荐成功', 'data': rec_movies})
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'推荐失败：{str(e)}'})


# =========================
# 8. API接口：交互反馈模块
# =========================
@app.route('/api/interact/rate', methods=['POST'])
def user_rate_movie():
    """用户评分（加权平均，避免新评分对原有评分影响过大）"""
    data = request.get_json()
    user_id = data.get('user_id')
    movie_id = data.get('movie_id')
    rating = data.get('rating')

    if not all([user_id, movie_id, rating]):
        return jsonify({'code': 400, 'msg': '参数不能为空'})
    
    # 验证评分范围（0.5-10.0）
    try:
        rating = float(rating)
        if rating < 0.5 or rating > 10.0:
            return jsonify({'code': 400, 'msg': '评分必须在0.5-10.0之间'})
    except:
        return jsonify({'code': 400, 'msg': '评分格式错误'})

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    try:
        # 1. 检查用户是否已经评过分
        cursor.execute(
            "SELECT id, rating FROM user_rating WHERE user_id = %s AND movie_id = %s",
            (user_id, movie_id)
        )
        existing_rating = cursor.fetchone()
        
        # 2. 获取电影当前的评分信息
        cursor.execute(
            "SELECT avg_rating, rating_count FROM movie WHERE movie_id = %s",
            (movie_id,)
        )
        movie_info = cursor.fetchone()
        
        if not movie_info:
            return jsonify({'code': 404, 'msg': '电影不存在'})
        
        old_avg = float(movie_info['avg_rating']) if movie_info['avg_rating'] else 0
        old_count = int(movie_info['rating_count']) if movie_info['rating_count'] else 0
        
        # 3. 插入或更新用户评分
        if existing_rating:
            # 用户已评过分，更新
            cursor.execute(
                "UPDATE user_rating SET rating = %s WHERE user_id = %s AND movie_id = %s",
                (rating, user_id, movie_id)
            )
            # 重新计算平均分：(旧总分 - 旧评分 + 新评分) / 人数
            new_avg = round((old_avg * old_count - float(existing_rating['rating']) + rating) / old_count, 2)
        else:
            # 新用户评分，插入
            cursor.execute(
                "INSERT INTO user_rating (user_id, movie_id, rating) VALUES (%s, %s, %s)",
                (user_id, movie_id, rating)
            )
            # 新平均分：(旧总分 + 新评分) / (人数+1)
            new_count = old_count + 1
            new_avg = round((old_avg * old_count + rating) / new_count, 2)
            old_count = new_count
        
        # 4. 更新电影的评分统计
        cursor.execute(
            "UPDATE movie SET avg_rating = %s, rating_count = %s WHERE movie_id = %s",
            (new_avg, old_count, movie_id)
        )
        
        conn.commit()
        
        # 5. 异步刷新推荐模型（不阻塞响应）
        try:
            from threading import Thread
            Thread(target=refresh_ratings).start()
        except:
            pass

        return jsonify({
            'code': 200, 
            'msg': '评分成功',
            'data': {
                'new_avg_rating': new_avg,
                'rating_count': old_count
            }
        })
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'评分失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/interact/favorite/toggle', methods=['POST'])
def toggle_favorite():
    """切换收藏状态"""
    data = request.get_json()
    user_id = data.get('user_id')
    movie_id = data.get('movie_id')
    
    if not all([user_id, movie_id]):
        return jsonify({'code': 400, 'msg': '参数不能为空'})
    
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            "SELECT id FROM user_favorite WHERE user_id = %s AND movie_id = %s",
            (user_id, movie_id)
        )
        existing = cursor.fetchone()
        
        if existing:
            cursor.execute("DELETE FROM user_favorite WHERE id = %s", (existing['id'],))
            cursor.execute("UPDATE movie SET favorite_count = favorite_count - 1 WHERE movie_id = %s", (movie_id,))
            is_favorite = False
            msg = '取消收藏成功'
        else:
            cursor.execute(
                "INSERT INTO user_favorite (user_id, movie_id) VALUES (%s, %s)",
                (user_id, movie_id)
            )
            cursor.execute("UPDATE movie SET favorite_count = favorite_count + 1 WHERE movie_id = %s", (movie_id,))
            is_favorite = True
            msg = '收藏成功'
        
        conn.commit()
        return jsonify({'code': 200, 'msg': msg, 'data': {'is_favorite': is_favorite}})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'操作失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/interact/favorites', methods=['GET'])
def get_favorites():
    """获取用户收藏列表"""
    user_id = request.args.get('user_id')
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 20))
    
    if not user_id:
        return jsonify({'code': 400, 'msg': '用户ID不能为空'})
    
    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT COUNT(*) as total FROM user_favorite WHERE user_id = %s", (user_id,))
        total = cursor.fetchone()['total']
        
        cursor.execute("""
            SELECT m.movie_id, m.title, m.genres, m.poster_url, m.avg_rating, f.create_time as favorite_time
            FROM user_favorite f
            JOIN movie m ON f.movie_id = m.movie_id
            WHERE f.user_id = %s
            ORDER BY f.create_time DESC
            LIMIT %s OFFSET %s
        """, (user_id, page_size, offset))
        favorites = cursor.fetchall()
        
        for f in favorites:
            if f.get('favorite_time'):
                f['favorite_time'] = f['favorite_time'].strftime('%Y-%m-%d %H:%M:%S')
        
        return jsonify({
            'code': 200, 'msg': '获取成功',
            'data': {'list': favorites, 'total': total, 'page': page, 'page_size': page_size}
        })
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/interact/comment', methods=['POST'])
def add_comment():
    """添加评论"""
    data = request.get_json()
    user_id = data.get('user_id')
    movie_id = data.get('movie_id')
    content = data.get('content')
    
    if not all([user_id, movie_id, content]):
        return jsonify({'code': 400, 'msg': '参数不能为空'})
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO movie_comment (user_id, movie_id, content) VALUES (%s, %s, %s)",
            (user_id, movie_id, content)
        )
        conn.commit()
        return jsonify({'code': 200, 'msg': '评论成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'评论失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/interact/comments/<int:movie_id>', methods=['GET'])
def get_comments(movie_id):
    """获取电影评论列表"""
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 20))
    
    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT COUNT(*) as total FROM movie_comment WHERE movie_id = %s AND status = 1", (movie_id,))
        total = cursor.fetchone()['total']
        
        cursor.execute("""
            SELECT c.id, c.content, c.create_time, u.user_id, u.nickname, u.avatar
            FROM movie_comment c
            JOIN user u ON c.user_id = u.user_id
            WHERE c.movie_id = %s AND c.status = 1
            ORDER BY c.create_time DESC
            LIMIT %s OFFSET %s
        """, (movie_id, page_size, offset))
        comments = cursor.fetchall()
        
        for c in comments:
            if c.get('create_time'):
                c['create_time'] = c['create_time'].strftime('%Y-%m-%d %H:%M:%S')
        
        return jsonify({
            'code': 200, 'msg': '获取成功',
            'data': {'list': comments, 'total': total, 'page': page, 'page_size': page_size}
        })
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/interact/history', methods=['POST'])
def add_history():
    """记录浏览历史"""
    data = request.get_json()
    user_id = data.get('user_id')
    movie_id = data.get('movie_id')
    
    if not all([user_id, movie_id]):
        return jsonify({'code': 400, 'msg': '参数不能为空'})
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO user_history (user_id, movie_id) VALUES (%s, %s)",
            (user_id, movie_id)
        )
        conn.commit()
        return jsonify({'code': 200, 'msg': '记录成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'记录失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/interact/history', methods=['GET'])
def get_history():
    """获取浏览历史"""
    user_id = request.args.get('user_id')
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 20))
    
    if not user_id:
        return jsonify({'code': 400, 'msg': '用户ID不能为空'})
    
    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT COUNT(DISTINCT movie_id) as total FROM user_history WHERE user_id = %s", (user_id,))
        total = cursor.fetchone()['total']
        
        cursor.execute("""
            SELECT m.movie_id, m.title, m.genres, m.poster_url, m.avg_rating, MAX(h.view_time) as last_view_time
            FROM user_history h
            JOIN movie m ON h.movie_id = m.movie_id
            WHERE h.user_id = %s
            GROUP BY m.movie_id, m.title, m.genres, m.poster_url, m.avg_rating
            ORDER BY last_view_time DESC
            LIMIT %s OFFSET %s
        """, (user_id, page_size, offset))
        history = cursor.fetchall()
        
        for h in history:
            if h.get('last_view_time'):
                h['last_view_time'] = h['last_view_time'].strftime('%Y-%m-%d %H:%M:%S')
        
        return jsonify({
            'code': 200, 'msg': '获取成功',
            'data': {'list': history, 'total': total, 'page': page, 'page_size': page_size}
        })
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/interact/ratings', methods=['GET'])
def get_user_ratings():
    """获取用户评分记录"""
    user_id = request.args.get('user_id')
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 20))
    
    if not user_id:
        return jsonify({'code': 400, 'msg': '用户ID不能为空'})
    
    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT COUNT(*) as total FROM user_rating WHERE user_id = %s", (user_id,))
        total = cursor.fetchone()['total']
        
        cursor.execute("""
            SELECT m.movie_id, m.title, m.genres, m.poster_url, r.rating, r.create_time as rating_time
            FROM user_rating r
            JOIN movie m ON r.movie_id = m.movie_id
            WHERE r.user_id = %s
            ORDER BY r.create_time DESC
            LIMIT %s OFFSET %s
        """, (user_id, page_size, offset))
        ratings_list = cursor.fetchall()
        
        for r in ratings_list:
            if r.get('rating_time'):
                r['rating_time'] = r['rating_time'].strftime('%Y-%m-%d %H:%M:%S')
            if r.get('rating'):
                r['rating'] = float(r['rating'])
        
        return jsonify({
            'code': 200, 'msg': '获取成功',
            'data': {'list': ratings_list, 'total': total, 'page': page, 'page_size': page_size}
        })
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


# =========================
# 9. API接口：管理员模块
# =========================
def admin_required(f):
    """管理员权限装饰器"""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        # 从query参数或JSON body中获取user_id
        user_id = request.args.get('user_id')
        if not user_id:
            # 尝试从JSON body中获取
            try:
                data = request.get_json()
                if data:
                    user_id = data.get('user_id')
            except:
                pass
        
        if not user_id:
            return jsonify({'code': 401, 'msg': '未登录'})
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT role FROM user WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if not user or user[0] != 1:
            return jsonify({'code': 403, 'msg': '无权限访问'})
        return f(*args, **kwargs)
    return decorated


@app.route('/api/admin/stats', methods=['GET'])
@admin_required
def get_admin_stats():
    """获取管理员统计数据"""
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        # 用户总数
        cursor.execute("SELECT COUNT(*) as count FROM user")
        user_count = cursor.fetchone()['count']
        
        # 电影总数
        cursor.execute("SELECT COUNT(*) as count FROM movie")
        movie_count = cursor.fetchone()['count']
        
        # 评分总数
        cursor.execute("SELECT COUNT(*) as count FROM user_rating")
        rating_count = cursor.fetchone()['count']
        
        # 评论总数
        cursor.execute("SELECT COUNT(*) as count FROM movie_comment")
        comment_count = cursor.fetchone()['count']
        
        # 热门电影 TOP 10
        cursor.execute("""
            SELECT movie_id, title, avg_rating, rating_count, view_count
            FROM movie
            WHERE status = 1
            ORDER BY rating_count DESC, avg_rating DESC
            LIMIT 10
        """)
        hot_movies = cursor.fetchall()
        
        # 添加排名
        for i, movie in enumerate(hot_movies, 1):
            movie['rank'] = i
        
        return jsonify({
            'code': 200,
            'msg': '获取成功',
            'data': {
                'stats': {
                    'user_count': user_count,
                    'movie_count': movie_count,
                    'rating_count': rating_count,
                    'comment_count': comment_count
                },
                'hot_movies': hot_movies
            }
        })
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/admin/movies', methods=['GET'])
@admin_required
def admin_get_movies():
    """管理员获取电影列表"""
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 10))
    keyword = request.args.get('keyword', '')
    
    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    
    try:
        where_clauses = []
        params = []
        
        if keyword:
            where_clauses.append("title LIKE %s")
            params.append(f'%{keyword}%')
        
        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM movie WHERE {where_sql}"
        cursor.execute(count_sql, params)
        total = cursor.fetchone()['total']
        
        # 查询列表
        list_sql = f"""
            SELECT movie_id, title, genres, release_date, director, actors,
                   poster_url, avg_rating, rating_count, status
            FROM movie
            WHERE {where_sql}
            ORDER BY movie_id
            LIMIT %s OFFSET %s
        """
        cursor.execute(list_sql, params + [page_size, offset])
        movies = cursor.fetchall()
        
        return jsonify({
            'code': 200,
            'msg': '获取成功',
            'data': {'list': movies, 'total': total, 'page': page, 'page_size': page_size}
        })
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/admin/movie/add', methods=['POST'])
@admin_required
def admin_add_movie():
    """管理员添加电影"""
    data = request.get_json()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO movie (movie_id, title, genres, release_date, director, actors,
                             description, poster_url, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 1)
        """, (
            data.get('movie_id'),
            data.get('title'),
            data.get('genres'),
            data.get('release_date'),
            data.get('director'),
            data.get('actors'),
            data.get('description'),
            data.get('poster_url')
        ))
        conn.commit()
        return jsonify({'code': 200, 'msg': '添加成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'添加失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/admin/movie/update', methods=['POST'])
@admin_required
def admin_update_movie():
    """管理员更新电影"""
    data = request.get_json()
    movie_id = data.get('movie_id')
    
    if not movie_id:
        return jsonify({'code': 400, 'msg': '电影ID不能为空'})
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        update_fields = []
        params = []
        for field in ['title', 'genres', 'release_date', 'director', 'actors', 'description', 'poster_url']:
            if field in data:
                update_fields.append(f"{field} = %s")
                params.append(data[field])
        
        if not update_fields:
            return jsonify({'code': 400, 'msg': '没有要更新的字段'})
        
        params.append(movie_id)
        sql = f"UPDATE movie SET {', '.join(update_fields)} WHERE movie_id = %s"
        cursor.execute(sql, params)
        conn.commit()
        return jsonify({'code': 200, 'msg': '更新成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'更新失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/admin/movie/toggle-status', methods=['POST'])
@admin_required
def admin_toggle_movie_status():
    """切换电影上下架状态"""
    data = request.get_json()
    movie_id = data.get('movie_id')
    status = data.get('status')
    
    if not all([movie_id, status is not None]):
        return jsonify({'code': 400, 'msg': '参数不能为空'})
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE movie SET status = %s WHERE movie_id = %s", (status, movie_id))
        conn.commit()
        return jsonify({'code': 200, 'msg': '操作成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'操作失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/admin/users', methods=['GET'])
@admin_required
def admin_get_users():
    """管理员获取用户列表"""
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 10))
    keyword = request.args.get('keyword', '')
    
    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    
    try:
        where_clauses = []
        params = []
        
        if keyword:
            where_clauses.append("username LIKE %s OR nickname LIKE %s")
            params.extend([f'%{keyword}%', f'%{keyword}%'])
        
        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM user WHERE {where_sql}"
        cursor.execute(count_sql, params)
        total = cursor.fetchone()['total']
        
        # 查询列表
        list_sql = f"""
            SELECT user_id, username, nickname, email, role, status, create_time
            FROM user
            WHERE {where_sql}
            ORDER BY user_id
            LIMIT %s OFFSET %s
        """
        cursor.execute(list_sql, params + [page_size, offset])
        users = cursor.fetchall()
        
        # 格式化时间
        for user in users:
            if user.get('create_time'):
                user['create_time'] = user['create_time'].strftime('%Y-%m-%d %H:%M:%S')
        
        return jsonify({
            'code': 200,
            'msg': '获取成功',
            'data': {'list': users, 'total': total, 'page': page, 'page_size': page_size}
        })
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/admin/user/toggle-status', methods=['POST'])
@admin_required
def admin_toggle_user_status():
    """切换用户启用/禁用状态"""
    data = request.get_json()
    admin_user_id = request.args.get('user_id') or data.get('user_id')  # 管理员ID
    target_user_id = data.get('target_user_id')  # 要操作的目标用户
    status = data.get('status')
    
    if not all([target_user_id, status is not None]):
        return jsonify({'code': 400, 'msg': '参数不能为空'})
    
    # 防止管理员禁用自己
    if str(admin_user_id) == str(target_user_id):
        return jsonify({'code': 400, 'msg': '不能禁用自己'})
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE user SET status = %s WHERE user_id = %s", (status, target_user_id))
        conn.commit()
        return jsonify({'code': 200, 'msg': '操作成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'操作失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/admin/comments', methods=['GET'])
@admin_required
def admin_get_comments():
    """管理员获取评论列表"""
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 10))
    comment_filter = request.args.get('filter', 'all')
    
    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    
    try:
        where_clauses = []
        params = []
        
        if comment_filter == 'approved':
            where_clauses.append("c.status = 1")
        elif comment_filter == 'hidden':
            where_clauses.append("c.status = 0")
        
        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
        
        # 查询总数
        count_sql = f"""
            SELECT COUNT(*) as total
            FROM movie_comment c
            JOIN movie m ON c.movie_id = m.movie_id
            WHERE {where_sql}
        """
        cursor.execute(count_sql, params)
        total = cursor.fetchone()['total']
        
        # 查询列表
        list_sql = f"""
            SELECT c.id, c.content, c.status, c.create_time,
                   m.title as movie_title, u.nickname
            FROM movie_comment c
            JOIN movie m ON c.movie_id = m.movie_id
            JOIN user u ON c.user_id = u.user_id
            WHERE {where_sql}
            ORDER BY c.create_time DESC
            LIMIT %s OFFSET %s
        """
        cursor.execute(list_sql, params + [page_size, offset])
        comments = cursor.fetchall()
        
        # 格式化时间
        for comment in comments:
            if comment.get('create_time'):
                comment['create_time'] = comment['create_time'].strftime('%Y-%m-%d %H:%M:%S')
        
        return jsonify({
            'code': 200,
            'msg': '获取成功',
            'data': {'list': comments, 'total': total, 'page': page, 'page_size': page_size}
        })
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/admin/comment/toggle-status', methods=['POST'])
@admin_required
def admin_toggle_comment_status():
    """切换评论显示/隐藏状态"""
    data = request.get_json()
    comment_id = data.get('comment_id')
    status = data.get('status')
    
    if not all([comment_id, status is not None]):
        return jsonify({'code': 400, 'msg': '参数不能为空'})
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE movie_comment SET status = %s WHERE id = %s", (status, comment_id))
        conn.commit()
        return jsonify({'code': 200, 'msg': '操作成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'操作失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/admin/comment/<int:comment_id>', methods=['DELETE'])
@admin_required
def admin_delete_comment(comment_id):
    """删除评论"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM movie_comment WHERE id = %s", (comment_id,))
        conn.commit()
        return jsonify({'code': 200, 'msg': '删除成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': f'删除失败：{str(e)}'})
    finally:
        cursor.close()
        conn.close()


# =========================
# 10. 启动后端服务
# =========================
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
