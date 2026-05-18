"""文件说明：电影模块接口：提供电影列表、详情、分类与外部数据聚合。"""

"""电影列表和详情相关接口。"""

from flask import Blueprint, jsonify, request
import pymysql
import requests

from config import TMDB_API_KEY
from db import get_db_connection
from recommenders import engine
from utils.auth import admin_required, get_current_user

# 创建蓝图
# routes/__init__.py 给它加了 /api/movie 前缀，
# 所以本文件所有路由都在 /api/movie/* 下
movie_bp = Blueprint("movie", __name__)
# TMDB 的 API 根地址
TMDB_API_BASE = "https://api.themoviedb.org/3"
# 超时时间
TMDB_TIMEOUT = 10
# TMDB 的影评接口固定每页 20 条
TMDB_REVIEW_PAGE_SIZE = 20
# TMDB 图片的基础 URL
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w185"
# 语言优先级：先中文后英文
TMDB_LANGUAGE_PRIORITY = ("zh-CN", "en-US", "")
# 地区优先级
TMDB_REGION_PRIORITY = ("CN", "US", "GB", "AU", "CA")
TMDB_REGION_LABELS = {
    "CN": "中国区",
    "US": "美国区",
    "GB": "英国区",
    "AU": "澳大利亚区",
    "CA": "加拿大区",
}
# 播放平台类型优先级
TMDB_PROVIDER_TYPE_PRIORITY = ("flatrate", "rent", "buy")


# int() 转 "1" 没问题。但转 ""、None、"abc" 会直接抛异常崩溃。
# 这个函数转成功就返回整数，转失败就返回默认值，不崩溃。
def _safe_int(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


# 转成小数
def _safe_float(value, default):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


# 封装了所有调 TMDB API 的公共逻辑
# params 传的是一个字典，
# 最常见的就是 {"language": "zh-CN"} 返回该语言的数据
# 作用：发一次 HTTP 请求到 TMDB 服务器，拿回 JSON 数据
def _fetch_tmdb_json(path, params=None):
    # 拼 API Key
    query = {"api_key": TMDB_API_KEY}
    # 合并额外参数，过滤空值，拼成新字典{"api_key": "xxx", "language": "zh-CN"}
    if params:
        query.update({key: value for key, value in params.items() if value not in (None, "")})

    response = requests.get(
        f"{TMDB_API_BASE}{path}", # 拼完整 URL
        params=query, # URL 参数
        timeout=TMDB_TIMEOUT, # 10 秒超时
    )
    # HTTP 状态码不是 2xx（比如 401 密钥无效、404 电影不存在、500 服务器错误）
    # → 直接抛异常，调用方 except 能捕获。
    response.raise_for_status()
    return response.json()


# 用多种语言调 TMDB 电影详情接口，返回一个候选列表。
# 中文数据可能不全（比如没有 homepage 官网链接），英文作为备选。
def _fetch_tmdb_detail_candidates(movie_id):
    candidates = []
    for language in TMDB_LANGUAGE_PRIORITY: # 电影优先级
        params = {"language": language} if language else None
        candidates.append((language or "default", _fetch_tmdb_json(f"/movie/{movie_id}", params)))
    return candidates


# 从上一轮拿到的三份候选里，选最好的一个。
# 优先级：有官网的 > 有标题或简介的 > 第一个（强制兜底）
def _choose_tmdb_detail(candidates):
    for language, data in candidates:
        if (data.get("homepage") or "").strip():
            return language, data

    for language, data in candidates:
        if (data.get("title") or data.get("overview") or "").strip():
            return language, data

    return candidates[0] if candidates else ("zh-CN", {})


# 把 TMDB 返回的预告片信息拼成可点击的观看链接。
def _video_url(site, key):
    # 防脏数据
    site_name = (site or "").lower()
    if not key:
        return ""
    if site_name == "youtube":
        return f"https://www.youtube.com/watch?v={key}"
    if site_name == "vimeo":
        return f"https://vimeo.com/{key}"
    return ""

# _fetch_tmdb_detail_candidates：先拿全部三份，再选（全量采集再筛选）
# _fetch_tmdb_videos_with_fallback：边拿边选，找到好的就停（提前退出）
# 用多语言调 TMDB 获取预告片列表，找到一个好的就立即返回，中文找不到好的就降级到英文。
def _fetch_tmdb_videos_with_fallback(movie_id):
    fallback = ("zh-CN", [])
    for language in TMDB_LANGUAGE_PRIORITY:
        params = {"language": language} if language else None
        data = _fetch_tmdb_json(f"/movie/{movie_id}/videos", params)
        results = data.get("results") or []
        if language == "zh-CN":
            fallback = ("zh-CN", results)
        trailer = _pick_tmdb_trailer(results) # 从这个列表里挑最好的预告片
        if trailer:
            return language or "default", trailer

    return fallback[0], _pick_tmdb_trailer(fallback[1])


# 从一堆视频里挑最好的那一个预告片。
# 好坏的判断标准：官方 YouTube 预告片 > 普通 YouTube 预告片 > 其他平台预告片 > 随便一个视频
def _pick_tmdb_trailer(videos):
    # 没有视频 → 直接放弃
    if not videos:
        return None

    # 来自youtobe
    def is_youtube(item):
        return (item.get("site") or "").lower() == "youtube"

    # 只要是预告片都行
    def is_trailer(item):
        return (item.get("type") or "").lower() == "trailer"

    ordered_groups = [
        [item for item in videos if is_youtube(item) and is_trailer(item) and item.get("official")],
        [item for item in videos if is_youtube(item) and is_trailer(item)],
        [item for item in videos if is_trailer(item)],
        [item for item in videos if is_youtube(item)],
        videos,
    ]
    # 从高到低取第一个
    for group in ordered_groups:
        if group:
            item = group[0]
            key = item.get("key") or ""
            site = item.get("site") or ""

            return {
                "name": item.get("name") or "Trailer",
                "site": site,
                "type": item.get("type") or "",
                "key": key,
                "url": _video_url(site, key),
            }

    return None


# TMDB 返回的播放平台数据字段很多，这个函数只挑前端需要的，并且把 logo 的相对路径拼成完整 URL。
def _normalize_provider(provider, provider_type):
    logo_path = provider.get("logo_path") or ""
    return {
        "provider_id": provider.get("provider_id"),
        "provider_name": provider.get("provider_name") or "",
        "logo_path": logo_path,
        "logo_url": f"{TMDB_IMAGE_BASE}{logo_path}" if logo_path else "",
        "type": provider_type,
    }


# TMDB 的一个地区返回的播放平台是按类型分组的（订阅、租赁、购买），同一个平台可能同时出现在多个类型里。
# 这个函数把它们合并成一份去重的列表。
def _providers_from_region(region_data):
    providers = [] # 存最终结果
    seen = set() # 记录"已经见过的 provider_id"
    for provider_type in TMDB_PROVIDER_TYPE_PRIORITY: # 播放优先级
        for provider in region_data.get(provider_type) or []:
            provider_id = provider.get("provider_id")
            if provider_id in seen:
                continue
            seen.add(provider_id)
            providers.append(_normalize_provider(provider, provider_type))
    return providers


# TMDB 返回全球多个国家的播放平台数据，按地区代码分组
def _choose_watch_region(provider_results):
    if not provider_results:
        return "", "", [], ""

    ordered_regions = list(TMDB_REGION_PRIORITY)
    ordered_regions.extend(
        region for region in sorted(provider_results.keys()) if region not in TMDB_REGION_PRIORITY
    )

    for region in ordered_regions:
        region_data = provider_results.get(region) or {}
        providers = _providers_from_region(region_data)
        if providers:
            return (
                region,
                TMDB_REGION_LABELS.get(region, f"{region}区"),
                providers,
                region_data.get("link") or "",
            )

    return "", "", [], ""


# TMDB 返回的每条影评字段又多又杂，这个函数挑出前端需要的字段，并把时间格式洗干净
def _normalize_tmdb_review(item):
    # 作者信息
    author_details = item.get("author_details") or {}
    # 内容
    raw_content = item.get("content") or ""
    content = raw_content.strip()
    if not content:
        return None
    # 作者名
    author = item.get("author") or author_details.get("username") or "TMDB用户"
    # 评分
    rating = author_details.get("rating")
    # 语言代码
    iso_lang = item.get("iso_639_1") or ""
    # 时间格式转换
    created_at = item.get("created_at") or item.get("updated_at") or ""
    publish_time = ""
    if created_at:
        publish_time = created_at.replace("T", " ").replace("Z", "")[:19]

    return {
        "review_id": item.get("id"),
        "author": author,
        "author_rating": rating,
        "language": iso_lang,
        "publish_time": publish_time,
        "url": item.get("url") or "",
        "content": content,
        "source": "TMDB",
    }


# 拼接请求url
def _fetch_tmdb_reviews(movie_id, language, page):
    #拼接
    params = {
        "api_key": TMDB_API_KEY,
        "page": page,
    }
    if language:
        params["language"] = language

    response = requests.get(
        f"{TMDB_API_BASE}/movie/{movie_id}/reviews", # 实际完整请求
        params=params,
        timeout=TMDB_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()


# 把前端的请求评论翻译成请求 TMDB 评论，再从 TMDB 返回的评论数据里切出前端要的那几片
#                                  （电影id，  语言，   前端要第几页， 前端每页多少条）
def _fetch_tmdb_reviews_local_page(movie_id, language, local_page, local_page_size):
    # 计算前端要从第几条开始
    start_index = (local_page - 1) * local_page_size
    # 计算 TMDB 对应第几页，因为 TMDB 每页 20 条，所以前端前 4 页都在 TMDB 第 1 页里
    current_tmdb_page = start_index // TMDB_REVIEW_PAGE_SIZE + 1
    # 计算从 TMDB 这一页的第几条开始取
    offset = start_index % TMDB_REVIEW_PAGE_SIZE

    collected = [] # 一个空列表，准备装影评
    total_results = 0 # 还不知道总共有多少条
    total_pages = 0 # 不知道总共有多少页

    # 现在影评还不够前端要的条数，继续去 TMDB 拿
    while len(collected) < local_page_size:
        # 拿一页 TMDB 的评论
        tmdb_data = _fetch_tmdb_reviews(movie_id=movie_id, language=language, page=current_tmdb_page)
        # 记下总数
        if not total_results:
            total_results = _safe_int(tmdb_data.get("total_results"), 0)
        # 记下总页数
        if not total_pages:
            total_pages = _safe_int(tmdb_data.get("total_pages"), 0)
        # 拿到这一页的影评列表
        current_items = tmdb_data.get("results") or []
        # 跳过前 offset 条
        if offset:
            current_items = current_items[offset:]
            offset = 0

        if not current_items:
            break
        # 还差几条
        remain = local_page_size - len(collected)
        collected.extend(current_items[:remain])
        # 够了退出
        if len(collected) >= local_page_size:
            break

        if total_pages and current_tmdb_page >= total_pages:
            break
        # 不够下一页
        current_tmdb_page += 1

    return {
        "results": collected,
        "total_results": total_results,
    }

# 看电影列表、搜索筛选、看详情、看排行榜
@movie_bp.route("/list", methods=["GET"])

def get_movie_list():
    # 读前端参数 args是Flask 的 request 对象身上的一个属性，专门用来取 URL 问号后面的参数
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 20))
    keyword = request.args.get("keyword", "").strip()
    genre = request.args.get("genre", "")
    sort = request.args.get("sort", "")
    year_min = _safe_int(request.args.get("year_min") or request.args.get("year_start"), None)
    year_max = _safe_int(request.args.get("year_max") or request.args.get("year_end"), None)
    rating_min = _safe_float(request.args.get("rating_min"), None)
    rating_max = _safe_float(request.args.get("rating_max"), None)

    offset = (page - 1) * page_size
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        where_clauses = ["status = 1"] # WHERE 条件片段列表（上架电影），下架的电影（status=0）
        params = [] # 给 %s 占位符填的值
        order_params = [] # 给 ORDER BY 里 %s 填的值（仅关键词搜索时用）

        if keyword:
            keyword_like = f"%{keyword}%" # 拼出 LIKE 的通配符
            search_fields = ["title", "genres", "director", "actors", "description"]
            where_clauses.append( # 拼出 OR 条件，加进 where_clauses 列表
                "(" + " OR ".join([f"{field} LIKE %s" for field in search_fields]) + ")"
            )
            # 把关键词拼在%s，因为search_fields有五个，所以关键词也要五个拼在五个搜索的关键词上
            params.extend([keyword_like] * len(search_fields))
            order_params.extend([keyword_like] * 5)
        if genre:
            # 类型字符串拆成列表
            genre_values = [item.strip() for item in genre.split(",") if item.strip()]
            # 逐个拼成 WHERE 条件
            for item in genre_values:
                where_clauses.append("genres LIKE %s")
                params.append(f"%{item}%")
        # 筛选年份和评分区间
        if year_min is not None:
            # CAST(... AS UNSIGNED) 把结果转成无符号整数比大小
            # NULLIF(release_date, '') 如果值是空字符串，转成 NULL
            where_clauses.append("CAST(NULLIF(release_date, '') AS UNSIGNED) >= %s")
            params.append(year_min)
        if year_max is not None: 
            where_clauses.append("CAST(NULLIF(release_date, '') AS UNSIGNED) <= %s")
            params.append(year_max)
        if rating_min is not None:
            where_clauses.append("avg_rating >= %s")
            params.append(rating_min)
        if rating_max is not None:
            where_clauses.append("avg_rating <= %s")
            params.append(rating_max)

        where_sql = " AND ".join(where_clauses)
        order_sql = "movie_id"
        # 给每部电影打一个相关性分数
        if keyword:
            order_sql = """
                CASE
                    WHEN title LIKE %s THEN 50
                    WHEN director LIKE %s THEN 40
                    WHEN actors LIKE %s THEN 30
                    WHEN genres LIKE %s THEN 20
                    WHEN description LIKE %s THEN 10
                    ELSE 0
                END DESC,
                rating_count DESC,
                avg_rating DESC,
                movie_id DESC
            """
        elif sort == "latest":
            order_sql = "create_time DESC, movie_id DESC"
        elif sort == "hot":
            order_sql = "rating_count DESC, avg_rating DESC, movie_id DESC"
        elif sort == "rating":
            order_sql = "avg_rating DESC, rating_count DESC, movie_id DESC"
        elif sort == "random":
            order_sql = "RAND()"

        # 查询筛选好的电影的总数
        cursor.execute(f"SELECT COUNT(*) AS total FROM movie WHERE {where_sql}", params)
        total = cursor.fetchone()["total"]

        cursor.execute(
            f"""
            SELECT movie_id, title, genres, release_date, director, actors,
                   poster_url, avg_rating, rating_count, view_count, favorite_count
            FROM movie
            WHERE {where_sql}
            ORDER BY {order_sql}
            LIMIT %s OFFSET %s
            """,
            params + order_params + [page_size, offset],
        )
        movie_list = cursor.fetchall()

        return jsonify(
            {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "list": movie_list,
                    "total": total,
                    "page": page,
                    "page_size": page_size,
                },
            }
        )
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@movie_bp.route("/detail/<int:movie_id>", methods=["GET"])
# 函数说明：获取「get_movie_detail」相关逻辑。
def get_movie_detail(movie_id):
    """返回电影完整详情以及当前用户的交互状态。"""
    current_user = get_current_user()
    user_id = current_user["user_id"] if current_user else None

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            "UPDATE movie SET view_count = view_count + 1 WHERE movie_id = %s AND status = 1",
            (movie_id,),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            return jsonify({"code": 404, "msg": "电影不存在或已下架"})

        cursor.execute("SELECT * FROM movie WHERE movie_id = %s AND status = 1", (movie_id,))
        movie = cursor.fetchone()
        if not movie:
            conn.rollback()
            return jsonify({"code": 404, "msg": "电影不存在或已下架"})

        if movie.get("create_time"):
            movie["create_time"] = movie["create_time"].strftime("%Y-%m-%d %H:%M:%S")
        if movie.get("update_time"):
            movie["update_time"] = movie["update_time"].strftime("%Y-%m-%d %H:%M:%S")

        movie["user_rating"] = None
        movie["is_favorite"] = False
        if user_id:
            cursor.execute(
                "SELECT rating FROM user_rating WHERE user_id = %s AND movie_id = %s",
                (user_id, movie_id),
            )
            rating = cursor.fetchone()
            if rating:
                movie["user_rating"] = float(rating["rating"])

            cursor.execute(
                "SELECT id FROM user_favorite WHERE user_id = %s AND movie_id = %s",
                (user_id, movie_id),
            )
            movie["is_favorite"] = cursor.fetchone() is not None

        conn.commit()

        return jsonify({"code": 200, "msg": "获取成功", "data": movie})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@movie_bp.route("/watch-sources/<int:movie_id>", methods=["GET"])
# 根据电影id返回电影详情页展示的手动维护观看来源
def get_movie_watch_sources(movie_id):
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute(
            """
            SELECT id, movie_id, platform_name, platform_url, source_type, note, sort_order
            FROM movie_watch_source
            WHERE movie_id = %s AND status = 1
            ORDER BY sort_order ASC, id ASC
            """,
            (movie_id,),
        )
        sources = cursor.fetchall()
        return jsonify({"code": 200, "msg": "获取成功", "data": sources})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@movie_bp.route("/watch-options/<int:movie_id>", methods=["GET"])
# 聚合 TMDB 详情、观看平台和预告片入口
def get_watch_options(movie_id):
    if not TMDB_API_KEY:
        return jsonify({"code": 503, "msg": "TMDB API key 未配置"})

    try:
        detail_candidates = _fetch_tmdb_detail_candidates(movie_id)
        detail_language, detail_data = _choose_tmdb_detail(detail_candidates)
        provider_data = _fetch_tmdb_json(f"/movie/{movie_id}/watch/providers")
        video_language, trailer = _fetch_tmdb_videos_with_fallback(movie_id)

        region_used, region_label, providers, provider_link = _choose_watch_region(
            (provider_data.get("results") or {})
        )
        homepage = (detail_data.get("homepage") or "").strip()
        language_used = detail_language
        if not homepage and trailer:
            language_used = video_language

        return jsonify(
            {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "language_used": language_used,
                    "detail_language_used": detail_language,
                    "video_language_used": video_language,
                    "region_used": region_used,
                    "region_label": region_label,
                    "providers": providers,
                    "provider_link": provider_link,
                    "homepage": homepage,
                    "trailer": trailer,
                },
            }
        )
    except requests.exceptions.RequestException as exc:
        return jsonify({"code": 502, "msg": f"获取 TMDB 观看方式失败: {str(exc)}"})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败: {str(exc)}"})


@movie_bp.route("/external-reviews/<int:movie_id>", methods=["GET"])
# 获取TMDB的外部影评
def get_external_reviews(movie_id):
    if not TMDB_API_KEY:
        return jsonify({"code": 503, "msg": "TMDB API key 未配置"})

    page = max(1, _safe_int(request.args.get("page"), 1))
    page_size = _safe_int(request.args.get("page_size"), 5)
    page_size = min(max(1, page_size), 10)
    language = (request.args.get("language") or "zh-CN").strip()
    fallback = str(request.args.get("fallback", "1")).strip().lower() not in {"0", "false", "no"}

    try:
        local_data = _fetch_tmdb_reviews_local_page(
            movie_id=movie_id,
            language=language,
            local_page=page,
            local_page_size=page_size,
        )
        results = local_data.get("results") or []
        total_results = local_data.get("total_results", 0)
        used_language = language

        if not results and fallback and language.lower() != "en-us":
            local_data = _fetch_tmdb_reviews_local_page(
                movie_id=movie_id,
                language="en-US",
                local_page=page,
                local_page_size=page_size,
            )
            results = local_data.get("results") or []
            total_results = local_data.get("total_results", 0)
            used_language = "en-US"

        normalized = []
        for item in results:
            parsed = _normalize_tmdb_review(item)
            if parsed:
                normalized.append(parsed)

        return jsonify(
            {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "list": normalized,
                    "total": total_results,
                    "page": page,
                    "page_size": page_size,
                    "language": used_language,
                },
            }
        )
    except requests.exceptions.RequestException as exc:
        return jsonify({"code": 502, "msg": f"获取 TMDB 影评失败: {str(exc)}"})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败: {str(exc)}"})


@movie_bp.route("/genres", methods=["GET"])
# 返回电影类型的去重列表
def get_genres():
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT DISTINCT genres FROM movie WHERE status = 1 AND genres IS NOT NULL")
        results = cursor.fetchall()
        genres_set = set()
        for row in results:
            if row[0]:
                for genre in row[0].split("|"):
                    genres_set.add(genre.strip())
        return jsonify({"code": 200, "msg": "获取成功", "data": sorted(list(genres_set))})
    except Exception as exc:
        return jsonify({"code": 500, "msg": f"获取失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()


@movie_bp.route("/update", methods=["POST"])
#管理员才能用
@admin_required
# 更新电影数据，刷新推荐引擎
def update_movie():
    data = request.get_json() or {}
    movie_id = data.get("movie_id")

    if not movie_id:
        return jsonify({"code": 400, "msg": "电影ID不能为空"})

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        update_fields = []
        params = []
        for field in [
            "title",
            "genres",
            "release_date",
            "director",
            "actors",
            "description",
            "poster_url",
            "status",
        ]:
            if field in data:
                update_fields.append(f"{field} = %s")
                params.append(data[field])

        if not update_fields:
            return jsonify({"code": 400, "msg": "没有要更新的字段"})

        params.append(movie_id)
        cursor.execute(
            f"UPDATE movie SET {', '.join(update_fields)} WHERE movie_id = %s",
            params,
        )
        conn.commit()
        sync_ok = engine.refresh_all()
        msg = "更新成功" if sync_ok else "更新成功，但推荐引擎同步失败，请重启后端"
        return jsonify({"code": 200, "msg": msg})
    except Exception as exc:
        conn.rollback()
        return jsonify({"code": 500, "msg": f"更新失败：{str(exc)}"})
    finally:
        cursor.close()
        conn.close()
