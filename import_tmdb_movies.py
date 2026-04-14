"""
import_tmdb_movies.py - 从 TMDB 导入中文电影数据。

使用前请先准备：
1. MySQL 数据库
2. TMDB API Key
3. 项目根目录下的 .env（可由 .env.example 复制而来）
"""

import time
from datetime import datetime

import pymysql
import requests
from werkzeug.security import generate_password_hash

from config import DB_CONFIG, DEFAULT_ADMIN_PASSWORD, TMDB_API_KEY


TMDB_BASE_URL = "https://api.themoviedb.org/3"

TOTAL_PAGES = 15
REQUEST_DELAY = 0.5
MAX_RETRIES = 3
TIMEOUT = 15


def get_db_connection():
    """创建数据库连接。"""
    return pymysql.connect(**DB_CONFIG)


def clear_database():
    """清空与电影导入相关的数据表，保留管理员用户。"""
    print("\n正在清空数据库...")
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        tables = [
            "movie_tag",
            "user_history",
            "movie_comment",
            "user_favorite",
            "user_rating",
            "movie",
        ]

        for table in tables:
            cursor.execute(f"TRUNCATE TABLE {table}")
            print(f"  已清空 {table}")

        cursor.execute("DELETE FROM user WHERE role = 0")
        print("  已删除普通用户，保留管理员账号")

        conn.commit()
        print("数据库清空完成。\n")
    except Exception as exc:
        conn.rollback()
        print(f"清空失败: {exc}")
        raise
    finally:
        cursor.close()
        conn.close()


def recreate_admin():
    """在重置导入时补齐默认管理员账号。"""
    print("正在检查管理员账户...")
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT user_id FROM user WHERE username = 'admin'")
        if cursor.fetchone():
            print("  管理员账户已存在")
            return

        cursor.execute(
            "INSERT INTO user (username, password, nickname, role) VALUES (%s, %s, %s, %s)",
            ("admin", generate_password_hash(DEFAULT_ADMIN_PASSWORD), "管理员", 1),
        )
        conn.commit()
        print("  管理员账户创建成功")
        print("  用户名: admin")
        print(f"  初始密码: {DEFAULT_ADMIN_PASSWORD}")
        print("  建议首次登录后立即修改密码")
    except Exception as exc:
        conn.rollback()
        print(f"  创建失败: {exc}")
    finally:
        cursor.close()
        conn.close()


def _request_tmdb(path, params, error_label):
    """统一处理 TMDB 请求与重试。"""
    url = f"{TMDB_BASE_URL}{path}"
    base_params = {"api_key": TMDB_API_KEY, "language": "zh-CN"}
    merged_params = {**base_params, **params}

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(url, params=merged_params, timeout=TIMEOUT)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout:
            print(f"      请求超时，重试 {attempt}/{MAX_RETRIES}")
        except requests.exceptions.ConnectionError as exc:
            print(f"      连接失败，重试 {attempt}/{MAX_RETRIES}: {exc}")
        except Exception as exc:
            print(f"      获取{error_label}失败: {exc}")
            if attempt == MAX_RETRIES:
                return None

        if attempt < MAX_RETRIES:
            time.sleep(2 if attempt == 1 else 3)

    return None


def get_popular_movies(page=1):
    """获取热门电影列表。"""
    data = _request_tmdb(
        "/movie/popular",
        {"region": "CN", "page": page},
        f"第 {page} 页热门电影",
    )
    return data or {"results": []}


def get_movie_details(movie_id):
    """获取电影详情。"""
    return _request_tmdb(
        f"/movie/{movie_id}",
        {"append_to_response": "credits,videos"},
        f"电影 {movie_id} 详情",
    )


def parse_movie_data(tmdb_data):
    """将 TMDB 电影详情整理成数据库结构。"""
    if not tmdb_data:
        return None

    credits = tmdb_data.get("credits", {})
    crew = credits.get("crew", [])
    cast = credits.get("cast", [])

    director = next((member["name"] for member in crew if member.get("job") == "Director"), None)
    actors = "|".join(member["name"] for member in cast[:5] if member.get("name")) or None

    poster_path = tmdb_data.get("poster_path")
    poster_url = f"https://image.tmdb.org/t/p/w500{poster_path}" if poster_path else None

    genres = "|".join(item["name"] for item in tmdb_data.get("genres", []) if item.get("name")) or None

    release_date = tmdb_data.get("release_date", "")
    release_year = release_date.split("-")[0] if release_date else None

    overview = tmdb_data.get("overview")
    if not overview or overview == "暂无相关剧情介绍":
        overview = None

    return {
        "movie_id": tmdb_data["id"],
        "title": tmdb_data.get("title", "未知"),
        "genres": genres,
        "release_date": release_year,
        "director": director,
        "actors": actors,
        "description": overview,
        "poster_url": poster_url,
        "avg_rating": round(tmdb_data.get("vote_average", 0), 2),
        "rating_count": max(tmdb_data.get("vote_count", 0), 100),
        "view_count": 0,
        "favorite_count": 0,
        "status": 1,
    }


def save_movie_to_db(movie_data):
    """保存电影到数据库。"""
    if not movie_data:
        return False

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT movie_id FROM movie WHERE movie_id = %s", (movie_data["movie_id"],))
        if cursor.fetchone():
            return "exists"

        cursor.execute(
            """
            INSERT INTO movie (
                movie_id, title, genres, release_date, director,
                actors, description, poster_url, avg_rating,
                rating_count, view_count, favorite_count, status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                movie_data["movie_id"],
                movie_data["title"],
                movie_data["genres"],
                movie_data["release_date"],
                movie_data["director"],
                movie_data["actors"],
                movie_data["description"],
                movie_data["poster_url"],
                movie_data["avg_rating"],
                movie_data["rating_count"],
                movie_data["view_count"],
                movie_data["favorite_count"],
                movie_data["status"],
            ),
        )
        conn.commit()
        return True
    except Exception as exc:
        conn.rollback()
        print(f"      保存失败: {exc}")
        return False
    finally:
        cursor.close()
        conn.close()


def _print_tmdb_key_setup_hint():
    print("\n错误：未检测到 TMDB_API_KEY。")
    print("  1. 访问 https://www.themoviedb.org/signup 注册并申请 API Key")
    print("  2. 将 .env.example 复制为 .env")
    print("  3. 在 .env 中填写 TMDB_API_KEY=你的_key")
    print("  4. 重新运行当前脚本")


def _get_existing_movie_count():
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT COUNT(*) AS count FROM movie")
        return cursor.fetchone()["count"]
    finally:
        cursor.close()
        conn.close()


def import_movies():
    """导入主流程。"""
    print("=" * 60)
    print("TMDB 电影数据导入工具")
    print("=" * 60)

    if not TMDB_API_KEY:
        _print_tmdb_key_setup_hint()
        return

    print("\n请选择导入模式：")
    print("  1. 增量导入（推荐） - 仅补充新电影，保留现有数据")
    print("  2. 完全重置 - 清空电影与交互数据后重新导入")

    mode = input("请输入选项 (1/2)，直接回车默认 1：").strip()

    if mode == "2":
        print("\n警告：这会清空当前电影数据、交互数据和普通用户。")
        confirm = input("确认继续请输入 yes：").strip().lower()
        if confirm != "yes":
            print("已取消操作。")
            return

        clear_database()
        recreate_admin()
        should_clear = True
    else:
        print("\n已选择增量导入模式。")
        should_clear = False

    start_time = datetime.now()

    try:
        if not should_clear:
            existing_count = _get_existing_movie_count()
            print(f"当前数据库已有 {existing_count} 部电影")

        print(f"\n开始获取电影列表，共 {TOTAL_PAGES} 页...")
        all_movies = []

        for page in range(1, TOTAL_PAGES + 1):
            print(f"  [{page}/{TOTAL_PAGES}] 获取热门电影列表")
            data = get_popular_movies(page)
            movies = data.get("results", [])
            all_movies.extend(movies)
            print(f"      获取到 {len(movies)} 部电影")

            if page < TOTAL_PAGES:
                time.sleep(REQUEST_DELAY)

        print(f"\n共获取到 {len(all_movies)} 部电影的基础信息")
        print("开始抓取详情并写入数据库...\n")

        success_count = 0
        fail_count = 0
        skip_count = 0

        for index, movie in enumerate(all_movies, 1):
            movie_id = movie["id"]
            title = movie.get("title", "未知")
            print(f"[{index}/{len(all_movies)}] 处理: {title}")

            details = get_movie_details(movie_id)
            if not details:
                fail_count += 1
                print("      跳过：无法获取详情")
                time.sleep(REQUEST_DELAY * 2)
                continue

            parsed_data = parse_movie_data(details)
            if not parsed_data:
                fail_count += 1
                print("      跳过：数据解析失败")
                continue

            result = save_movie_to_db(parsed_data)
            if result == "exists":
                skip_count += 1
                print("      已存在，跳过")
            elif result:
                success_count += 1
                print("      导入成功")
            else:
                fail_count += 1

            if index % 10 == 0:
                print(f"  当前进度: {index}/{len(all_movies)}，暂停 2 秒")
                time.sleep(2)
            else:
                time.sleep(REQUEST_DELAY)

        duration = (datetime.now() - start_time).total_seconds()

        print("\n" + "=" * 60)
        print("数据导入完成")
        print("=" * 60)
        print("统计信息：")
        print(f"  新导入: {success_count} 部")
        print(f"  已存在: {skip_count} 部")
        print(f"  失败跳过: {fail_count} 部")
        print(f"  总耗时: {duration:.2f} 秒")
        if success_count + skip_count > 0:
            print(f"  平均速度: {(success_count + skip_count) / duration:.2f} 部/秒")
        print("\n下一步：")
        print("  1. 启动后端: python app.py")
        print("  2. 启动前端: cd movie-recommender-front && npm run serve")
        print("  3. 使用管理员账号登录: admin")
        print(f"  4. 管理员初始密码: {DEFAULT_ADMIN_PASSWORD}")
        print("=" * 60)
    except KeyboardInterrupt:
        print("\n\n用户中断了导入流程。")
    except Exception as exc:
        print(f"\n导入失败: {exc}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    import_movies()
