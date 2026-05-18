"""文件说明：数据导入脚本：从 TMDB 拉取电影数据并写入本地数据库。"""

"""
import_tmdb_movies.py - 从 TMDB 导入中文电影数据。

使用前请先准备：
1. MySQL 数据库
2. TMDB API Key
3. 项目根目录下的 .env（可由 .env.example 复制而来）
"""

import os
import re
import time
from datetime import datetime

import pymysql
import requests
from werkzeug.security import generate_password_hash

from config import DB_CONFIG, DEFAULT_ADMIN_PASSWORD, TMDB_API_KEY


TMDB_BASE_URL = "https://api.themoviedb.org/3"

TMDB_MAX_PAGE_LIMIT = 500 # TMDB 的 API 最多给 500 页


# 安全读取工具
def _get_int_env(name, default):
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


# 小数读取
def _get_float_env(name, default):
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


TOTAL_PAGES = max(1, min(_get_int_env("TMDB_IMPORT_PAGES", 15), TMDB_MAX_PAGE_LIMIT))
# 每请求一次 TMDB 后停 0.3 秒，防止触发限流
REQUEST_DELAY = max(0.0, _get_float_env("TMDB_REQUEST_DELAY", 0.5))
# 请求失败最多重试3次
MAX_RETRIES = max(1, _get_int_env("TMDB_MAX_RETRIES", 3))
# HTTP 请求超时 15 秒
TIMEOUT = max(5, _get_int_env("TMDB_TIMEOUT", 15))
# 目标导入 5000 部电影
TARGET_MOVIE_COUNT = max(0, _get_int_env("TMDB_TARGET_COUNT", 0))
# 每导入 50 部电影停一下
BATCH_PAUSE_EVERY = max(0, _get_int_env("TMDB_BATCH_PAUSE_EVERY", 10))
# 暂停 1 秒
BATCH_PAUSE_SECONDS = max(0.0, _get_float_env("TMDB_BATCH_PAUSE_SECONDS", 2.0))

#默认用热门榜
TMDB_IMPORT_SOURCE = os.getenv("TMDB_IMPORT_SOURCE", "popular").strip().lower()
TMDB_REGION = os.getenv("TMDB_REGION", "CN").strip().upper() or "CN"
TMDB_LANGUAGE = os.getenv("TMDB_LANGUAGE", "zh-CN").strip() or "zh-CN"

DISCOVER_YEAR_SELECTION = os.getenv("TMDB_DISCOVER_YEARS", "").strip()
DISCOVER_YEAR_START = _get_int_env("TMDB_DISCOVER_YEAR_START", 1980)
DISCOVER_YEAR_END = _get_int_env("TMDB_DISCOVER_YEAR_END", datetime.now().year)
DISCOVER_PAGES_PER_YEAR = max(
    1,
    min(_get_int_env("TMDB_DISCOVER_PAGES_PER_YEAR", 50), TMDB_MAX_PAGE_LIMIT),
)
DISCOVER_SORT_BY = os.getenv("TMDB_DISCOVER_SORT_BY", "popularity.desc").strip() or "popularity.desc"


# 保证开始年份肯定小于等于结束年份。
def _normalize_year_range():
    start_year = DISCOVER_YEAR_START
    end_year = DISCOVER_YEAR_END
    if start_year > end_year:
        start_year, end_year = end_year, start_year
    return start_year, end_year


# 把用户输入的年份字符串解析成整数列表。
# 输入 "2024"       → [2024]
# 输入 "2020-2024"  → [2020, 2021, 2022, 2023, 2024]
# 输入 "2018,2020,2024" → [2018, 2020, 2024]
def _parse_discover_years(raw_value):
    raw = (raw_value or "").strip()
    if not raw:
        raise ValueError("年份不能为空")

    current_year = datetime.now().year + 1
    parsed_years = set()
    # 切割token
    tokens = [token.strip() for token in re.split(r"[，,、;；]+", raw) if token.strip()]

    if not tokens:
        raise ValueError("未识别到有效年份")

    # 处理单个年份
    for token in tokens:
        single_match = re.fullmatch(r"\d{4}", token)
        range_match = re.fullmatch(r"(\d{4})\s*[-~至]\s*(\d{4})", token)

        if single_match:
            year = int(token)
            if year > current_year:
                raise ValueError(f"年份 {year} 超出允许范围")
            parsed_years.add(year)
            continue

        if range_match:
            start_year = int(range_match.group(1))
            end_year = int(range_match.group(2))
            if start_year > current_year or end_year > current_year:
                raise ValueError(f"年份范围 {token} 超出允许范围")
            if start_year > end_year:
                start_year, end_year = end_year, start_year
            parsed_years.update(range(start_year, end_year + 1))
            continue

        raise ValueError(f"无法识别的年份格式: {token}")

    return sorted(parsed_years)


# 算出"按年份全量导入"时要导入哪些年份。
# 优先看 .env 里有没有写死的年份，没写就从 1980 到今年全部导入。
def _get_default_discover_years():
    if DISCOVER_YEAR_SELECTION:
        return _parse_discover_years(DISCOVER_YEAR_SELECTION)

    start_year, end_year = _normalize_year_range()
    return list(range(start_year, end_year + 1))


#  把 [2020,2021,2022,2024,2026] 
# 这种年份列表变成好看的可读字符串 "2020-2022, 2024, 2026"
# （连续的合并，断开的分开）。
def _format_discover_years(years):
    if not years:
        return ""

    normalized_years = sorted(set(int(year) for year in years))
    segments = []
    start_year = normalized_years[0]
    end_year = normalized_years[0]

    for year in normalized_years[1:]:
        if year == end_year + 1:
            end_year = year
            continue
        segments.append(str(start_year) if start_year == end_year else f"{start_year}-{end_year}")
        start_year = year
        end_year = year

    segments.append(str(start_year) if start_year == end_year else f"{start_year}-{end_year}")
    return ", ".join(segments)


# 命令行交互式让用户输入年份。
# 打出提示 → 用户输入 → 解析 → 解析失败就重新问，直到输入正确或回车用默认值。
def _prompt_discover_years():
    default_years = _get_default_discover_years()
    default_year_text = _format_discover_years(default_years)

    print("\n请输入要导入的年份。")
    print("  支持格式：单年（2024）、范围（2018-2020）、多个年份（2018,2020,2024）")
    print(f"  直接回车则使用默认年份：{default_year_text}")

    while True:
        year_input = input("请输入年份：").strip()
        if not year_input:
            return default_years
        try:
            return _parse_discover_years(year_input)
        except ValueError as exc:
            print(f"输入有误：{exc}，请重新输入。")


# 连接数据库
def get_db_connection():
    """创建数据库连接。"""
    return pymysql.connect(**DB_CONFIG)


# 清空与电影导入相关的数据表，保留管理员用户
def clear_database():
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


# 在重置导入时补齐默认管理员账号
def recreate_admin():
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


# 整个脚本调 TMDB API 的统一入口。
# 带上 API Key 和语言参数，失败自动重试（最多 3 次），
# 处理超时、限流、网络错误等情况
def _request_tmdb(path, params, error_label):
    url = f"{TMDB_BASE_URL}{path}"
    base_params = {"api_key": TMDB_API_KEY, "language": TMDB_LANGUAGE}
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
        except requests.exceptions.HTTPError as exc:
            status_code = getattr(exc.response, "status_code", None)
            if status_code == 429:
                retry_after = 2
                if exc.response is not None:
                    header_val = exc.response.headers.get("Retry-After")
                    if header_val and str(header_val).isdigit():
                        retry_after = max(1, int(header_val))
                print(f"      TMDB 限流(429)，重试 {attempt}/{MAX_RETRIES}，等待 {retry_after} 秒")
                if attempt < MAX_RETRIES:
                    time.sleep(retry_after)
                    continue
            print(f"      获取{error_label}失败: HTTP {status_code} - {exc}")
            if attempt == MAX_RETRIES:
                return None
        except Exception as exc:
            print(f"      获取{error_label}失败: {exc}")
            if attempt == MAX_RETRIES:
                return None

        if attempt < MAX_RETRIES:
            time.sleep(2 if attempt == 1 else 3)

    return None


# 获取热门电影列表。
def get_popular_movies(page=1):
    data = _request_tmdb(
        "/movie/popular",
        {"region": TMDB_REGION, "page": page},
        f"第 {page} 页热门电影",
    )
    return data or {"results": []}


# 按 discover 接口获取电影列表，可按年份抓取
def get_discover_movies(page=1, year=None):
    params = {
        "region": TMDB_REGION,
        "page": page,
        "sort_by": DISCOVER_SORT_BY,
        "include_adult": "false",
        "include_video": "false",
    }
    if year is not None:
        params["primary_release_year"] = year

    data = _request_tmdb(
        "/discover/movie",
        params,
        f"discover 列表 年份={year}, page={page}",
    )
    return data or {"results": [], "total_pages": 0}


# 获取电影详情。
def get_movie_details(movie_id):
    return _request_tmdb(
        f"/movie/{movie_id}",
        {"append_to_response": "credits,videos"},
        f"电影 {movie_id} 详情",
    )


# 将 TMDB 电影详情整理成数据库结构。
def parse_movie_data(tmdb_data):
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


# 保存电影到数据库。
def save_movie_to_db(movie_data):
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


# TMDB API Key 没配时，打印一段设置指南告诉用户去哪注册
def _print_tmdb_key_setup_hint():
    print("\n错误：未检测到 TMDB_API_KEY。")
    print("  1. 访问 https://www.themoviedb.org/signup 注册并申请 API Key")
    print("  2. 将 .env.example 复制为 .env")
    print("  3. 在 .env 中填写 TMDB_API_KEY=你的_key")
    print("  4. 重新运行当前脚本")


# 增量导入时查看数据库里已有多少部电影，打印给用户看
def _get_existing_movie_count():
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT COUNT(*) AS count FROM movie")
        return cursor.fetchone()["count"]
    finally:
        cursor.close()
        conn.close()


#  把用户的输入（"1"/"2"/"popular"/"discover"/直接回车）
# 统一翻译成 "popular" 或 "discover" 两种模式
def _resolve_import_source(choice):
    raw = (choice or "").strip().lower()
    if not raw:
        raw = TMDB_IMPORT_SOURCE

    if raw in {"2", "discover", "full", "all", "year"}:
        return "discover"
    return "popular"


#  从 /movie/popular 逐页抓取电影 ID 列表。
# 遍历 TOTAL_PAGES 页，每页去重加入列表，到达目标数量提前停。
# 每页之间 sleep(REQUEST_DELAY) 防止触发限流
def _collect_movies_from_popular():
    all_movies = []
    seen_ids = set()

    print(f"\n开始获取热门电影列表，共 {TOTAL_PAGES} 页...")
    if TARGET_MOVIE_COUNT > 0:
        print(f"目标导入数量: 约 {TARGET_MOVIE_COUNT} 部（按去重后的电影数提前停止）")

    for page in range(1, TOTAL_PAGES + 1):
        print(f"  [{page}/{TOTAL_PAGES}] 获取热门电影列表")
        data = get_popular_movies(page)
        movies = data.get("results", [])

        new_count = 0
        for movie in movies:
            movie_id = movie.get("id")
            if not movie_id or movie_id in seen_ids:
                continue
            seen_ids.add(movie_id)
            all_movies.append(movie)
            new_count += 1

        print(f"      本页新增 {new_count} 部，累计 {len(all_movies)} 部")
        if TARGET_MOVIE_COUNT > 0 and len(all_movies) >= TARGET_MOVIE_COUNT:
            all_movies = all_movies[:TARGET_MOVIE_COUNT]
            print(f"      已达到目标数量 {TARGET_MOVIE_COUNT}，提前结束列表抓取")
            break

        if page < TOTAL_PAGES:
            time.sleep(REQUEST_DELAY)

    return all_movies


# 按年份从 /discover/movie 逐页抓取电影 ID 列表。
# 遍历每个年份 → 每页 → 去重加入。支持目标数量提前停，每页间 sleep

# def _collect_movies_from_discover(years=None):
#     all_movies = []
#     seen_ids = set()
#     discover_years = years or _get_default_discover_years()
#     year_text = _format_discover_years(discover_years)

#     print("\n开始按年份全量抓取（discover/movie）...")
#     print(f"年份范围: {start_year}-{end_year}")
#     print(f"每年最多抓取: {DISCOVER_PAGES_PER_YEAR} 页")
#     print(f"排序方式: {DISCOVER_SORT_BY}")
#     if TARGET_MOVIE_COUNT > 0:
#         print(f"目标导入数量: 约 {TARGET_MOVIE_COUNT} 部（按去重后的电影数提前停止）")

#     for year in range(start_year, end_year + 1):
#         print(f"\n  [年份 {year}] 开始抓取")
#         year_total_pages = DISCOVER_PAGES_PER_YEAR

#         for page in range(1, DISCOVER_PAGES_PER_YEAR + 1):
#             data = get_discover_movies(page=page, year=year)
#             movies = data.get("results", [])

#             if page == 1:
#                 api_total_pages = int(data.get("total_pages") or 0)
#                 if api_total_pages > 0:
#                     year_total_pages = min(api_total_pages, DISCOVER_PAGES_PER_YEAR, TMDB_MAX_PAGE_LIMIT)
#                 print(f"      年份 {year} 可抓取页数: {year_total_pages}")

#             if not movies:
#                 print(f"      第 {page} 页无数据，结束该年份抓取")
#                 break

#             new_count = 0
#             for movie in movies:
#                 movie_id = movie.get("id")
#                 if not movie_id or movie_id in seen_ids:
#                     continue
#                 seen_ids.add(movie_id)
#                 all_movies.append(movie)
#                 new_count += 1

#             print(f"      [{page}/{year_total_pages}] 本页新增 {new_count} 部，累计 {len(all_movies)} 部")

#             if TARGET_MOVIE_COUNT > 0 and len(all_movies) >= TARGET_MOVIE_COUNT:
#                 all_movies = all_movies[:TARGET_MOVIE_COUNT]
#                 print(f"      已达到目标数量 {TARGET_MOVIE_COUNT}，提前结束全量抓取")
#                 return all_movies

#             if page >= year_total_pages:
#                 break

#             time.sleep(REQUEST_DELAY)

#     return all_movies


# 按年份从 /discover/movie 逐页抓取电影 ID 列表。
# 遍历每个年份 → 每页 → 去重加入。支持目标数量提前停，每页间 sleep。
def _collect_movies_from_discover(years=None):
    all_movies = []
    seen_ids = set()
    discover_years = years or _get_default_discover_years()
    year_text = _format_discover_years(discover_years)

    print("\n开始按年份全量抓取（discover/movie）...")
    print(f"导入年份: {year_text}")
    print(f"每年最多抓取 {DISCOVER_PAGES_PER_YEAR} 页")
    print(f"排序方式: {DISCOVER_SORT_BY}")
    if TARGET_MOVIE_COUNT > 0:
        print(f"目标导入数量: 约 {TARGET_MOVIE_COUNT} 部（按去重后的电影数提前停止）")

    for year in discover_years:
        print(f"\n  [年份 {year}] 开始抓取")
        year_total_pages = DISCOVER_PAGES_PER_YEAR

        for page in range(1, DISCOVER_PAGES_PER_YEAR + 1):
            data = get_discover_movies(page=page, year=year)
            movies = data.get("results", [])

            if page == 1:
                api_total_pages = int(data.get("total_pages") or 0)
                if api_total_pages > 0:
                    year_total_pages = min(api_total_pages, DISCOVER_PAGES_PER_YEAR, TMDB_MAX_PAGE_LIMIT)
                print(f"      年份 {year} 可抓取页数: {year_total_pages}")

            if not movies:
                print(f"      第 {page} 页无数据，结束该年份抓取")
                break

            new_count = 0
            for movie in movies:
                movie_id = movie.get("id")
                if not movie_id or movie_id in seen_ids:
                    continue
                seen_ids.add(movie_id)
                all_movies.append(movie)
                new_count += 1

            print(f"      [{page}/{year_total_pages}] 本页新增 {new_count} 部，累计 {len(all_movies)} 部")

            if TARGET_MOVIE_COUNT > 0 and len(all_movies) >= TARGET_MOVIE_COUNT:
                all_movies = all_movies[:TARGET_MOVIE_COUNT]
                print(f"      已达到目标数量 {TARGET_MOVIE_COUNT}，提前结束全量抓取")
                return all_movies

            if page >= year_total_pages:
                break

            time.sleep(REQUEST_DELAY)

    return all_movies


# 根据用户选择的来源模式，分发到上面两个采集函数之一
def _collect_movie_candidates(source_mode, discover_years=None):
    if source_mode == "discover":
        return _collect_movies_from_discover(discover_years)
    return _collect_movies_from_popular()

"""
① 选导入模式（增量/重置）
② 选数据来源（热门/按年）
③ 抓取电影 ID 列表
④ 逐部获取详情 → 解析 → 存入数据库
⑤ 打印统计
"""
# def import_movies():
#     """导入主流程。"""
#     print("=" * 60)
#     print("TMDB 电影数据导入工具")
#     print("=" * 60)

#     if not TMDB_API_KEY:
#         _print_tmdb_key_setup_hint()
#         return

#     print("\n请选择导入模式：")
#     print("  1. 增量导入（推荐） - 仅补充新电影，保留现有数据")
#     print("  2. 完全重置 - 清空电影与交互数据后重新导入")

#     mode = input("请输入选项 (1/2)，直接回车默认 1：").strip()

#     if mode == "2":
#         print("\n警告：这会清空当前电影数据、交互数据和普通用户。")
#         confirm = input("确认继续请输入 yes：").strip().lower()
#         if confirm != "yes":
#             print("已取消操作。")
#             return

#         clear_database()
#         recreate_admin()
#         should_clear = True
#     else:
#         print("\n已选择增量导入模式。")
#         should_clear = False

#     default_source_hint = "2" if TMDB_IMPORT_SOURCE == "discover" else "1"
#     print("\n请选择数据来源：")
#     print("  1. 热门榜导入（movie/popular）")
#     print("  2. 全量导入（discover/movie 按年份）")
#     source_choice = input(f"请输入选项 (1/2)，直接回车默认 {default_source_hint}：").strip()
#     source_mode = _resolve_import_source(source_choice)
#     if source_mode == "discover":
#         print("\n已选择全量导入（discover 按年份）。")
#     else:
#         print("\n已选择热门榜导入（popular）。")

#     start_time = datetime.now()

#     try:
#         if not should_clear:
#             existing_count = _get_existing_movie_count()
#             print(f"当前数据库已有 {existing_count} 部电影")

#         all_movies = _collect_movie_candidates(source_mode)

#         print(f"\n共获取到 {len(all_movies)} 部电影的基础信息")
#         print("开始抓取详情并写入数据库...\n")

#         success_count = 0
#         fail_count = 0
#         skip_count = 0

#         for index, movie in enumerate(all_movies, 1):
#             movie_id = movie["id"]
#             title = movie.get("title", "未知")
#             print(f"[{index}/{len(all_movies)}] 处理: {title}")

#             details = get_movie_details(movie_id)
#             if not details:
#                 fail_count += 1
#                 print("      跳过：无法获取详情")
#                 time.sleep(REQUEST_DELAY * 2)
#                 continue

#             parsed_data = parse_movie_data(details)
#             if not parsed_data:
#                 fail_count += 1
#                 print("      跳过：数据解析失败")
#                 continue

#             result = save_movie_to_db(parsed_data)
#             if result == "exists":
#                 skip_count += 1
#                 print("      已存在，跳过")
#             elif result:
#                 success_count += 1
#                 print("      导入成功")
#             else:
#                 fail_count += 1

#             if BATCH_PAUSE_EVERY > 0 and index % BATCH_PAUSE_EVERY == 0:
#                 if BATCH_PAUSE_SECONDS > 0:
#                     print(
#                         f"  当前进度: {index}/{len(all_movies)}，暂停 {BATCH_PAUSE_SECONDS:g} 秒"
#                     )
#                     time.sleep(BATCH_PAUSE_SECONDS)
#             else:
#                 time.sleep(REQUEST_DELAY)

#         duration = (datetime.now() - start_time).total_seconds()

#         print("\n" + "=" * 60)
#         print("数据导入完成")
#         print("=" * 60)
#         print("统计信息：")
#         print(f"  新导入: {success_count} 部")
#         print(f"  已存在: {skip_count} 部")
#         print(f"  失败跳过: {fail_count} 部")
#         print(f"  总耗时: {duration:.2f} 秒")
#         if success_count + skip_count > 0:
#             print(f"  平均速度: {(success_count + skip_count) / duration:.2f} 部/秒")
#         print("\n下一步：")
#         print("  1. 启动后端: python app.py")
#         print("  2. 启动前端: cd movie-recommender-front && npm run serve")
#         print("  3. 使用管理员账号登录: admin")
#         print(f"  4. 管理员初始密码: {DEFAULT_ADMIN_PASSWORD}")
#         print("=" * 60)
#     except KeyboardInterrupt:
#         print("\n\n用户中断了导入流程。")
#     except Exception as exc:
#         print(f"\n导入失败: {exc}")
#         import traceback

#         traceback.print_exc()



"""
① 选导入模式（增量/重置）
② 选数据来源（热门/按年）
③ 抓取电影 ID 列表
④ 逐部获取详情 → 解析 → 存入数据库
⑤ 打印统计
"""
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

    default_source_hint = "2" if TMDB_IMPORT_SOURCE == "discover" else "1"
    print("\n请选择数据来源：")
    print("  1. 热门榜导入（movie/popular）")
    print("  2. 全量导入（discover/movie 按年份）")
    source_choice = input(f"请输入选项 (1/2)，直接回车默认 {default_source_hint}：").strip()
    source_mode = _resolve_import_source(source_choice)
    discover_years = None

    if source_mode == "discover":
        print("\n已选择全量导入（discover 按年份）。")
        discover_years = _prompt_discover_years()
        print(f"已选择导入年份：{_format_discover_years(discover_years)}")
    else:
        print("\n已选择热门榜导入（popular）。")

    start_time = datetime.now()

    try:
        if not should_clear:
            existing_count = _get_existing_movie_count()
            print(f"当前数据库已有 {existing_count} 部电影")

        all_movies = _collect_movie_candidates(source_mode, discover_years=discover_years)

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

            if BATCH_PAUSE_EVERY > 0 and index % BATCH_PAUSE_EVERY == 0:
                if BATCH_PAUSE_SECONDS > 0:
                    print(f"  当前进度: {index}/{len(all_movies)}，暂停 {BATCH_PAUSE_SECONDS:g} 秒")
                    time.sleep(BATCH_PAUSE_SECONDS)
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
        if duration > 0 and success_count + skip_count > 0:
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
