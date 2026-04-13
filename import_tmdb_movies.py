"""
import_tmdb_movies.py - 从TMDB导入真实中文电影数据
使用前需要先注册TMDB账号获取API Key: https://www.themoviedb.org/settings/api
"""
import requests
import pymysql
import time
import os
from datetime import datetime
from werkzeug.security import generate_password_hash

# =========================
# 配置区域
# =========================

# TMDB API配置（请替换为你的API Key）
TMDB_API_KEY = os.getenv('TMDB_API_KEY', '1271c08a7d8fb75d91859f78d23a68b4')
TMDB_BASE_URL = 'https://api.themoviedb.org/3'

# 数据库配置
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '123456',  # 修改为你的MySQL密码
    'database': 'movie_recommender_db2',
    'charset': 'utf8mb4'
}

# 导入配置
TOTAL_PAGES = 15  # 获取多少页电影（每页20部）
REQUEST_DELAY = 0.5  # 请求间隔（秒），避免被封
MAX_RETRIES = 3  # 最大重试次数
TIMEOUT = 15  # 请求超时时间（秒）


# =========================
# 工具函数
# =========================

def get_db_connection():
    """创建数据库连接"""
    return pymysql.connect(**DB_CONFIG)


def clear_database():
    """清空所有数据表"""
    print("\n🗑️  正在清空数据库...")
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # 按外键依赖顺序清空
        tables = [
            'movie_tag',
            'user_history',
            'movie_comment',
            'user_favorite',
            'user_rating',
            'movie',
        ]
        
        for table in tables:
            cursor.execute(f"TRUNCATE TABLE {table}")
            print(f"   ✅ 已清空 {table}")
        
        # 保留用户表，但删除普通用户（保留管理员）
        cursor.execute("DELETE FROM user WHERE role = 0")
        print(f"   ✅ 已清空普通用户（保留管理员）")
        
        conn.commit()
        print("✅ 数据库清空完成！\n")
    except Exception as e:
        conn.rollback()
        print(f"❌ 清空失败：{e}")
        raise
    finally:
        cursor.close()
        conn.close()


def recreate_admin():
    """重新创建管理员账户"""
    print("🔐 正在创建管理员账户...")
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # 检查是否已存在admin
        cursor.execute("SELECT user_id FROM user WHERE username = 'admin'")
        if cursor.fetchone():
            print("   ⚠️  管理员账户已存在")
            return
        
        admin_pwd = generate_password_hash('123456')
        cursor.execute(
            "INSERT INTO user (username, password, nickname, role) VALUES (%s, %s, %s, %s)",
            ('admin', admin_pwd, '管理员', 1)
        )
        conn.commit()
        print("   ✅ 管理员账户创建成功 (用户名: admin, 密码: 123456)")
    except Exception as e:
        conn.rollback()
        print(f"   ❌ 创建失败：{e}")
    finally:
        cursor.close()
        conn.close()


# =========================
# TMDB API调用
# =========================

def get_popular_movies(page=1, retries=0):
    """获取热门电影列表（带重试机制）"""
    url = f"{TMDB_BASE_URL}/movie/popular"
    params = {
        'api_key': TMDB_API_KEY,
        'language': 'zh-CN',
        'region': 'CN',
        'page': page
    }
    
    for attempt in range(MAX_RETRIES):
        try:
            response = requests.get(url, params=params, timeout=TIMEOUT)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout:
            print(f"      ⚠️  超时，重试 {attempt + 1}/{MAX_RETRIES}...")
            time.sleep(2)  # 重试前等待2秒
        except requests.exceptions.ConnectionError as e:
            print(f"      ⚠️  连接错误: {e}，重试 {attempt + 1}/{MAX_RETRIES}...")
            time.sleep(3)  # 连接错误等待更久
        except Exception as e:
            print(f"      ❌ 获取第{page}页失败: {e}")
            if attempt < MAX_RETRIES - 1:
                time.sleep(2)
            else:
                return {'results': []}
    
    print(f"      ❌ 第{page}页多次重试后仍失败")
    return {'results': []}


def get_movie_details(movie_id, retries=0):
    """获取电影详细信息（带重试机制）"""
    url = f"{TMDB_BASE_URL}/movie/{movie_id}"
    params = {
        'api_key': TMDB_API_KEY,
        'language': 'zh-CN',
        'append_to_response': 'credits,videos'
    }
    
    for attempt in range(MAX_RETRIES):
        try:
            response = requests.get(url, params=params, timeout=TIMEOUT)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout:
            if attempt < MAX_RETRIES - 1:
                print(f"         ⚠️  超时，重试 {attempt + 1}/{MAX_RETRIES}...")
                time.sleep(2)
            else:
                print(f"         ❌ 获取电影{movie_id}详情超时（已重试{MAX_RETRIES}次）")
                return None
        except requests.exceptions.ConnectionError as e:
            if attempt < MAX_RETRIES - 1:
                print(f"         ⚠️  连接错误，重试 {attempt + 1}/{MAX_RETRIES}...")
                time.sleep(3)
            else:
                print(f"         ❌ 获取电影{movie_id}详情连接失败")
                return None
        except Exception as e:
            print(f"         ❌ 获取电影{movie_id}详情失败: {e}")
            if attempt < MAX_RETRIES - 1:
                time.sleep(2)
            else:
                return None
    
    return None


def parse_movie_data(tmdb_data):
    """解析TMDB数据为数据库格式"""
    if not tmdb_data:
        return None
    
    credits = tmdb_data.get('credits', {})
    crew = credits.get('crew', [])
    cast = credits.get('cast', [])
    
    # 提取导演
    director = next((c['name'] for c in crew if c['job'] == 'Director'), None)
    
    # 提取前5位演员
    actors_list = [c['name'] for c in cast[:5] if c.get('name')]
    actors = '|'.join(actors_list) if actors_list else None
    
    # 海报URL
    poster_path = tmdb_data.get('poster_path')
    poster_url = f"https://image.tmdb.org/t/p/w500{poster_path}" if poster_path else None
    
    # 类型
    genres_list = [g['name'] for g in tmdb_data.get('genres', []) if g.get('name')]
    genres = '|'.join(genres_list) if genres_list else None
    
    # 上映年份
    release_date = tmdb_data.get('release_date', '')
    release_year = release_date.split('-')[0] if release_date else None
    
    # 简介
    overview = tmdb_data.get('overview')
    if not overview or overview == '暂无相关剧情介绍':
        overview = None
    
    return {
        'movie_id': tmdb_data['id'],
        'title': tmdb_data.get('title', '未知'),
        'genres': genres,
        'release_date': release_year,
        'director': director,
        'actors': actors,
        'description': overview,
        'poster_url': poster_url,
        'avg_rating': round(tmdb_data.get('vote_average', 0), 2),  # TMDB是10分制，直接使用
        'rating_count': max(tmdb_data.get('vote_count', 0), 100),  # 设置最小评分人数，避免权重失衡
        'view_count': 0,
        'favorite_count': 0,
        'status': 1
    }


def save_movie_to_db(movie_data):
    """保存电影到数据库"""
    if not movie_data:
        return False
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # 先检查是否已存在
        cursor.execute("SELECT movie_id FROM movie WHERE movie_id = %s", (movie_data['movie_id'],))
        if cursor.fetchone():
            return 'exists'  # 已存在，标记为跳过
        
        sql = """
        INSERT INTO movie (
            movie_id, title, genres, release_date, director, 
            actors, description, poster_url, avg_rating, 
            rating_count, view_count, favorite_count, status
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        cursor.execute(sql, (
            movie_data['movie_id'],
            movie_data['title'],
            movie_data['genres'],
            movie_data['release_date'],
            movie_data['director'],
            movie_data['actors'],
            movie_data['description'],
            movie_data['poster_url'],
            movie_data['avg_rating'],
            movie_data['rating_count'],
            movie_data['view_count'],
            movie_data['favorite_count'],
            movie_data['status']
        ))
        
        conn.commit()
        return True
        
    except Exception as e:
        conn.rollback()
        print(f"      ❌ 保存失败: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


# =========================
# 主流程
# =========================

def import_movies():
    """主导入函数"""
    print("=" * 60)
    print("🎬 TMDB电影数据导入工具")
    print("=" * 60)
    
    # 检查API Key
    if TMDB_API_KEY == 'your_api_key_here':
        print("\n❌ 错误：请先设置TMDB API Key")
        print("   1. 访问 https://www.themoviedb.org/signup 注册账号")
        print("   2. 在设置中获取API Key")
        print("   3. 设置环境变量: export TMDB_API_KEY=your_key")
        print("   4. 或直接修改脚本中的 TMDB_API_KEY 变量")
        return
    
    # 选择导入模式
    print("\n请选择导入模式：")
    print("  1. 增量导入（推荐）- 只添加新电影，保留已有数据")
    print("  2. 完全重置 - 清空所有数据后重新导入")
    
    mode = input("请输入选项 (1/2)，直接回车默认选1：").strip()
    
    if mode == '2':
        print("\n⚠️  警告：此操作将清空现有电影数据！")
        confirm = input("确认继续？输入 yes 开始：")
        
        if confirm.lower() != 'yes':
            print("❌ 操作已取消")
            return
        
        # 清空数据库
        clear_database()
        # 重新创建管理员
        recreate_admin()
        should_clear = True
    else:
        print("\n✅ 选择增量导入模式，保留现有数据")
        should_clear = False
    
    start_time = datetime.now()
    
    try:
        # 如果不是清空模式，先统计现有数据
        if not should_clear:
            conn = get_db_connection()
            cursor = conn.cursor(pymysql.cursors.DictCursor)  # 使用DictCursor
            cursor.execute("SELECT COUNT(*) as count FROM movie")
            existing_count = cursor.fetchone()['count']
            cursor.close()
            conn.close()
            print(f"📊 当前数据库已有 {existing_count} 部电影")
        
        # 获取电影列表
        print(f"\n📊 开始获取电影数据（共{TOTAL_PAGES}页）...")
        all_movies = []
        
        for page in range(1, TOTAL_PAGES + 1):
            print(f"   [{page}/{TOTAL_PAGES}] 获取第{page}页...")
            data = get_popular_movies(page)
            movies = data.get('results', [])
            all_movies.extend(movies)
            print(f"      ✅ 获取 {len(movies)} 部电影")
            
            # 避免请求过快
            if page < TOTAL_PAGES:
                time.sleep(REQUEST_DELAY)
        
        print(f"\n✅ 共获取 {len(all_movies)} 部电影的基本信息")
        print(f"🔍 开始获取详细信息并导入...\n")
        
        # 逐个获取详情并导入
        success_count = 0
        fail_count = 0
        skip_count = 0  # 跳过的数量（已存在）
        
        for i, movie in enumerate(all_movies, 1):
            movie_id = movie['id']
            title = movie.get('title', '未知')
            
            print(f"[{i}/{len(all_movies)}] 处理: {title}")
            
            # 获取详细信息（带重试）
            details = get_movie_details(movie_id)
            
            if not details:
                fail_count += 1
                print(f"      ⚠️  跳过（无法获取详情）")
                # 失败后增加等待时间
                time.sleep(REQUEST_DELAY * 2)
                continue
            
            # 解析数据
            parsed_data = parse_movie_data(details)
            
            if not parsed_data:
                fail_count += 1
                print(f"      ⚠️  跳过（数据解析失败）")
                continue
            
            # 保存到数据库
            result = save_movie_to_db(parsed_data)
            
            if result == 'exists':
                skip_count += 1
                print(f"      ⏭️  已存在，跳过")
            elif result:
                success_count += 1
                print(f"      ✅ 导入成功")
            else:
                fail_count += 1
            
            # 控制请求频率
            if i % 10 == 0:
                print(f"   📊 进度: {i}/{len(all_movies)}，休息2秒...")
                time.sleep(2)
            else:
                time.sleep(REQUEST_DELAY)
        
        # 5. 统计结果
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        print("\n" + "=" * 60)
        print("✅ 数据导入完成！")
        print("=" * 60)
        print(f"📊 统计信息：")
        print(f"   - 新导入: {success_count} 部")
        print(f"   - 已存在: {skip_count} 部（跳过）")
        print(f"   - 失败跳过: {fail_count} 部")
        print(f"   - 总耗时: {duration:.2f} 秒")
        if success_count + skip_count > 0:
            print(f"   - 平均速度: {(success_count + skip_count)/duration:.2f} 部/秒")
        print(f"\n🎯 下一步：")
        print(f"   1. 启动后端: python app.py")
        print(f"   2. 启动前端: cd movie-recommender-front && npm run serve")
        print(f"   3. 使用管理员账号登录: admin / 123456")
        print("=" * 60)
        
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断操作")
    except Exception as e:
        print(f"\n❌ 导入过程出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    import_movies()
