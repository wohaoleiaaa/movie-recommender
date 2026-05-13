"""文件说明：推荐引擎核心：构建模型状态并实现内容、协同、SVD 与混合推荐。"""

"""Shared recommendation engine state and helpers."""

from threading import RLock

import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from db import get_sqlalchemy_engine
from utils.preference import classify_movie_era, normalize_era_preference, split_preferred_genres


POSITIVE_PREFERENCE_RATING = 7.0
EXPLICIT_FEEDBACK_WEIGHT = 1.0
FAVORITE_FEEDBACK_WEIGHT = 0.8
RECENT_HISTORY_LIMIT = 10
HISTORY_FEEDBACK_MAX_WEIGHT = 0.5
HISTORY_FEEDBACK_MIN_WEIGHT = 0.3
GENRE_MATCH_BOOST_PER_HIT = 0.12
GENRE_MATCH_BOOST_CAP = 0.36
ERA_PREFERENCE_WEIGHTS = {
    "all": {"new": 1.0, "middle": 1.0, "old": 1.0},
    "new": {"new": 1.22, "middle": 1.0, "old": 0.9},
    "old": {"new": 0.9, "middle": 1.0, "old": 1.22},
}

movies = pd.DataFrame(
    columns=[
        "movie_id",
        "title",
        "genres",
        "release_date",
        "director",
        "actors",
        "description",
        "avg_rating",
        "rating_count",
    ]
)
ratings = pd.DataFrame(columns=["user_id", "movie_id", "rating"])
tags = pd.DataFrame(columns=["user_id", "movie_id", "tag"])

user_movie_matrix = pd.DataFrame()
item_sim_matrix = np.array([])
item_movie_id_to_idx = {}

svd = None
svd_pred_df = pd.DataFrame()

content_sim_matrix = np.array([])
content_movie_id_to_idx = {}

_state_lock = RLock()


# 函数说明：从数据库加载上架电影基础信息，供推荐模型使用。
def _load_movies(sql_engine):
    """Load active movie features used by recommendation logic."""
    return pd.read_sql(
        """
        SELECT movie_id, title, genres, release_date, director, actors, description,
               avg_rating, rating_count
        FROM movie
        WHERE status = 1
        """,
        sql_engine,
    )


# 函数说明：加载用户评分数据，作为协同过滤和 SVD 的输入。
def _load_ratings(sql_engine):
    return pd.read_sql("SELECT user_id, movie_id, rating FROM user_rating", sql_engine)


# 函数说明：加载电影标签表（若不存在则返回空表）。
def _load_tags(sql_engine):
    has_tags = pd.read_sql("SHOW TABLES LIKE 'movie_tag'", sql_engine).shape[0] > 0
    if has_tags:
        return pd.read_sql("SELECT user_id, movie_id, tag FROM movie_tag", sql_engine)
    return pd.DataFrame(columns=["user_id", "movie_id", "tag"])


# 函数说明：清洗文本字段，统一分隔符和空白字符。
def _normalize_content_text(value):
    """Normalize separators and whitespace in content fields."""
    if pd.isna(value):
        return ""

    text = str(value).strip()
    if not text:
        return ""

    for old, new in (
        ("|", " "),
        ("/", " "),
        (",", " "),
        ("，", " "),
        ("、", " "),
        ("\n", " "),
        ("\r", " "),
        ("\t", " "),
    ):
        text = text.replace(old, new)

    return " ".join(text.split())


# 函数说明：通过重复文本来提高某个字段的特征权重。
def _repeat_weighted_text(text, repeat_count):
    """Approximate field importance with simple repeated concatenation."""
    if not text or repeat_count <= 0:
        return ""
    return " ".join([text] * repeat_count)


# 函数说明：拼接类型/导演/演员/简介，生成电影内容特征文本。
def _build_movie_content(row):
    """
    Build the text used by the content model.

    Current version only relies on stable metadata fields:
    - genres
    - director
    - actors
    - description

    movie_tag is intentionally left out for now. The table remains a reserved
    extension point and does not block the current recommendation upgrade.
    """
    genres_text = _normalize_content_text(row.get("genres"))
    director_text = _normalize_content_text(row.get("director"))
    actors_text = _normalize_content_text(row.get("actors"))
    description_text = _normalize_content_text(row.get("description"))

    parts = [
        _repeat_weighted_text(genres_text, 3),
        _repeat_weighted_text(director_text, 2),
        _repeat_weighted_text(actors_text, 1),
        _repeat_weighted_text(description_text, 1),
    ]

    return " ".join(part for part in parts if part)


# 函数说明：把分数统一归一化到 0-1，便于多路分数融合。
def _normalize_score_series(scores):
    """Normalize one score series into a stable 0-1 range."""
    if len(scores) == 0:
        return scores

    min_score = float(scores.min())
    max_score = float(scores.max())
    if max_score > min_score:
        return (scores - min_score) / (max_score - min_score + 1e-8)
    if max_score > 0:
        return scores / (max_score + 1e-8)
    return scores * 0


# 函数说明：基于评分构建用户-电影矩阵、物品相似度和 SVD 预测矩阵。
def _build_rating_models(ratings_df):
    """Build collaborative filtering and matrix factorization state."""
    rating_state = {
        "svd": None,
        "svd_pred_df": pd.DataFrame(),
        "user_movie_matrix": pd.DataFrame(),
        "item_sim_matrix": np.array([]),
        "item_movie_id_to_idx": {},
    }

    if len(ratings_df) == 0:
        return rating_state

    user_movie_matrix_df = ratings_df.pivot_table(
        index="user_id", columns="movie_id", values="rating"
    ).fillna(0)
    item_sim_matrix_arr = cosine_similarity(user_movie_matrix_df.T)
    item_movie_id_to_idx_map = {
        movie_id: idx for idx, movie_id in enumerate(user_movie_matrix_df.columns)
    }

    rating_state.update(
        {
            "user_movie_matrix": user_movie_matrix_df,
            "item_sim_matrix": item_sim_matrix_arr,
            "item_movie_id_to_idx": item_movie_id_to_idx_map,
        }
    )

    if user_movie_matrix_df.shape[1] == 0:
        return rating_state

    n_components = min(
        100,
        user_movie_matrix_df.shape[1] - 1,
        user_movie_matrix_df.shape[0] - 1,
    )
    if n_components <= 0:
        return rating_state

    svd_model = TruncatedSVD(n_components=n_components, random_state=42)
    user_features = svd_model.fit_transform(user_movie_matrix_df)
    movie_features = svd_model.components_.T
    svd_pred_df_local = pd.DataFrame(
        np.dot(user_features, movie_features.T),
        index=user_movie_matrix_df.index,
        columns=user_movie_matrix_df.columns,
    )

    rating_state.update({"svd": svd_model, "svd_pred_df": svd_pred_df_local})
    return rating_state


# 函数说明：基于电影文本构建 TF-IDF 向量和内容相似度矩阵。
def _build_content_model(movies_df):
    """Build the TF-IDF content similarity matrix."""
    if len(movies_df) == 0:
        return {
            "movies": movies_df,
            "content_sim_matrix": np.array([]),
            "content_movie_id_to_idx": {},
        }

    movies_df = movies_df.copy()
    movies_df["content"] = movies_df.apply(_build_movie_content, axis=1)
    if not movies_df["content"].str.strip().any():
        return {
            "movies": movies_df,
            "content_sim_matrix": np.zeros((len(movies_df), len(movies_df))),
            "content_movie_id_to_idx": pd.Series(
                movies_df.index, index=movies_df["movie_id"]
            ).to_dict(),
        }

    tfidf = TfidfVectorizer(stop_words="english")
    tfidf_matrix = tfidf.fit_transform(movies_df["content"])

    return {
        "movies": movies_df,
        "content_sim_matrix": cosine_similarity(tfidf_matrix, tfidf_matrix),
        "content_movie_id_to_idx": pd.Series(
            movies_df.index, index=movies_df["movie_id"]
        ).to_dict(),
    }


# 函数说明：给某部种子电影累加偏好权重。
def _add_seed_weight(seed_weights, movie_id, weight):
    """Accumulate one positive content seed weight."""
    if movie_id is None or weight <= 0:
        return
    seed_weights[movie_id] = seed_weights.get(movie_id, 0.0) + float(weight)


# 函数说明：按最近浏览时间给历史电影分配权重。
def _build_history_seed_weights(history_movie_ids):
    """Assign recency-aware weights to recent browse history."""
    history_movie_ids = [movie_id for movie_id in history_movie_ids if movie_id is not None]
    if not history_movie_ids:
        return []

    if len(history_movie_ids) == 1:
        return [(history_movie_ids[0], HISTORY_FEEDBACK_MAX_WEIGHT)]

    step = (HISTORY_FEEDBACK_MAX_WEIGHT - HISTORY_FEEDBACK_MIN_WEIGHT) / (
        len(history_movie_ids) - 1
    )
    weighted_history = []
    for idx, movie_id in enumerate(history_movie_ids):
        weight = HISTORY_FEEDBACK_MAX_WEIGHT - idx * step
        weighted_history.append((movie_id, weight))
    return weighted_history


# 函数说明：汇总评分/收藏/历史行为，生成内容推荐的种子权重。
def build_content_seed_weights(
    user_id,
    ratings_df,
    favorite_movie_ids=None,
    history_movie_ids=None,
):
    """
    Build content seeds from explicit and implicit feedback.

    Explicit feedback:
    - high ratings

    Implicit feedback:
    - favorites
    - recent browse history

    Comments are intentionally excluded from direct recommendation scoring.
    Without sentiment analysis, comment text cannot be safely interpreted as a
    stable positive signal.
    """
    seed_weights = {}

    user_likes = ratings_df[
        (ratings_df["user_id"] == user_id)
        & (ratings_df["rating"] >= POSITIVE_PREFERENCE_RATING)
    ]
    for movie_id in user_likes["movie_id"].tolist():
        _add_seed_weight(seed_weights, movie_id, EXPLICIT_FEEDBACK_WEIGHT)

    for movie_id in favorite_movie_ids or []:
        _add_seed_weight(seed_weights, movie_id, FAVORITE_FEEDBACK_WEIGHT)

    for movie_id, weight in _build_history_seed_weights(history_movie_ids or []):
        _add_seed_weight(seed_weights, movie_id, weight)

    return seed_weights


# 函数说明：用种子电影和内容相似度计算候选电影分数。
def get_content_scores(seed_movie_weights, state=None):
    """Score active movies with the cached content similarity matrix."""
    state = state or get_state()
    movies_df = state["movies"]
    content_sim_matrix_arr = state["content_sim_matrix"]
    content_movie_id_to_idx_map = state["content_movie_id_to_idx"]

    scores = pd.Series(0.0, index=movies_df["movie_id"], dtype=float)
    if len(movies_df) == 0 or len(content_sim_matrix_arr) == 0 or not seed_movie_weights:
        return scores

    raw_scores = np.zeros(len(movies_df))
    for movie_id, weight in seed_movie_weights.items():
        if movie_id not in content_movie_id_to_idx_map or weight <= 0:
            continue
        idx = content_movie_id_to_idx_map[movie_id]
        raw_scores += content_sim_matrix_arr[idx] * weight

    scores = pd.Series(raw_scores, index=movies_df["movie_id"], dtype=float)
    return _normalize_score_series(scores)


# 函数说明：根据类型匹配度计算偏好加权倍率。
def _genre_preference_multiplier(movie_genres, preferred_genre_set):
    """Calculate a soft multiplier from genre overlap."""
    if not preferred_genre_set:
        return 1.0

    movie_genre_set = set(split_preferred_genres(movie_genres))
    if not movie_genre_set:
        return 1.0

    overlap_count = len(movie_genre_set & preferred_genre_set)
    if overlap_count <= 0:
        return 1.0

    boost = min(overlap_count * GENRE_MATCH_BOOST_PER_HIT, GENRE_MATCH_BOOST_CAP)
    return 1.0 + boost


# 函数说明：根据年代偏好计算偏好加权倍率。
def _era_preference_multiplier(release_date, era_preference):
    """Calculate a soft multiplier from era preference."""
    normalized_era_preference = normalize_era_preference(era_preference)
    movie_era = classify_movie_era(release_date)
    return ERA_PREFERENCE_WEIGHTS[normalized_era_preference].get(movie_era, 1.0)


# 函数说明：把用户偏好倍率应用到推荐分数上。
def apply_preference_weights(
    scores,
    preferred_genres="",
    era_preference="all",
    state=None,
):
    """Softly adjust ranking scores with saved user preferences."""
    if len(scores) == 0:
        return scores

    preferred_genre_set = set(split_preferred_genres(preferred_genres))
    normalized_era_preference = normalize_era_preference(era_preference)
    if not preferred_genre_set and normalized_era_preference == "all":
        return scores

    state = state or get_state()
    movies_df = state["movies"]
    weighted_scores = scores.astype(float).copy()
    candidate_movies = movies_df[movies_df["movie_id"].isin(weighted_scores.index)]

    for row in candidate_movies.itertuples(index=False):
        multiplier = 1.0
        multiplier *= _genre_preference_multiplier(row.genres, preferred_genre_set)
        multiplier *= _era_preference_multiplier(row.release_date, normalized_era_preference)
        weighted_scores.at[row.movie_id] = float(weighted_scores.at[row.movie_id]) * multiplier

    return weighted_scores


# 函数说明：返回内容推荐结果（支持排除已看并截取 TopN）。
def get_content_recommendations(
    seed_movie_weights,
    top_n=10,
    exclude_movie_ids=None,
    state=None,
    preferred_genres="",
    era_preference="all",
):
    """Return ranked content recommendation ids."""
    state = state or get_state()
    scores = get_content_scores(seed_movie_weights, state=state)
    scores = apply_preference_weights(
        scores,
        preferred_genres=preferred_genres,
        era_preference=era_preference,
        state=state,
    )
    if exclude_movie_ids:
        scores = scores.drop(list(set(exclude_movie_ids)), errors="ignore")
    scores = scores[scores > 0]
    return scores.sort_values(ascending=False).head(top_n).index.tolist()


# 函数说明：计算冷启动场景的基础热度分数。
def get_cold_start_scores(state=None):
    """Build base popularity scores for cold-start ranking."""
    state = state or get_state()
    movies_df = state["movies"]
    if len(movies_df) == 0:
        return pd.Series(dtype=float)

    candidate_df = movies_df.copy()
    if "rating_count" in candidate_df.columns:
        candidate_df["rating_count"] = pd.to_numeric(
            candidate_df["rating_count"], errors="coerce"
        ).fillna(0)
    else:
        candidate_df["rating_count"] = 0

    if "avg_rating" in candidate_df.columns:
        candidate_df["avg_rating"] = pd.to_numeric(
            candidate_df["avg_rating"], errors="coerce"
        ).fillna(0.0)
    else:
        candidate_df["avg_rating"] = 0.0

    candidate_df = candidate_df.sort_values(
        by=["rating_count", "avg_rating", "movie_id"],
        ascending=[False, False, False],
    )

    count_scores = pd.Series(
        np.log1p(candidate_df["rating_count"].astype(float).values),
        index=candidate_df["movie_id"],
        dtype=float,
    )
    rating_scores = pd.Series(
        candidate_df["avg_rating"].astype(float).values,
        index=candidate_df["movie_id"],
        dtype=float,
    )

    normalized_scores = _normalize_score_series(count_scores) * 0.6 + _normalize_score_series(
        rating_scores
    ) * 0.4
    if len(normalized_scores) == 0:
        return normalized_scores

    if float(normalized_scores.max()) <= 0:
        normalized_scores = pd.Series(
            1.0,
            index=candidate_df["movie_id"],
            dtype=float,
        )

    return normalized_scores


# 函数说明：在冷启动下结合偏好返回推荐结果。
def get_cold_start_recommendations(
    top_n=10,
    exclude_movie_ids=None,
    state=None,
    preferred_genres="",
    era_preference="all",
):
    """Return preference-aware cold-start recommendation ids."""
    state = state or get_state()
    scores = get_cold_start_scores(state=state)
    scores = apply_preference_weights(
        scores,
        preferred_genres=preferred_genres,
        era_preference=era_preference,
        state=state,
    )
    if exclude_movie_ids:
        scores = scores.drop(list(set(exclude_movie_ids)), errors="ignore")
    scores = scores[scores > 0]
    return scores.sort_values(ascending=False).head(top_n).index.tolist()


# 函数说明：组装完整推荐状态（数据表 + 各类模型矩阵）。
def _build_state(movies_df, ratings_df, tags_df):
    state = {"movies": movies_df, "ratings": ratings_df, "tags": tags_df}
    state.update(_build_rating_models(ratings_df))
    state.update(_build_content_model(movies_df))
    return state


# 函数说明：把新状态一次性写入全局缓存，供接口读取。
def _apply_state(state):
    global movies, ratings, tags
    global user_movie_matrix, item_sim_matrix, item_movie_id_to_idx
    global svd, svd_pred_df, content_sim_matrix, content_movie_id_to_idx

    with _state_lock:
        movies = state["movies"]
        ratings = state["ratings"]
        tags = state["tags"]
        user_movie_matrix = state["user_movie_matrix"]
        item_sim_matrix = state["item_sim_matrix"]
        item_movie_id_to_idx = state["item_movie_id_to_idx"]
        svd = state["svd"]
        svd_pred_df = state["svd_pred_df"]
        content_sim_matrix = state["content_sim_matrix"]
        content_movie_id_to_idx = state["content_movie_id_to_idx"]


# 函数说明：全量加载数据库并构建完整推荐状态。
def _load_full_state():
    sql_engine = get_sqlalchemy_engine()
    movies_df = _load_movies(sql_engine)
    ratings_df = _load_ratings(sql_engine)
    tags_df = _load_tags(sql_engine)
    return _build_state(movies_df, ratings_df, tags_df)


# 函数说明：仅刷新评分相关模型，复用现有电影内容状态。
def _load_rating_only_state():
    sql_engine = get_sqlalchemy_engine()
    ratings_df = _load_ratings(sql_engine)
    with _state_lock:
        current_movies = movies
        current_tags = tags
        current_content_sim_matrix = content_sim_matrix
        current_content_movie_id_to_idx = content_movie_id_to_idx

    state = {
        "movies": current_movies,
        "ratings": ratings_df,
        "tags": current_tags,
        "content_sim_matrix": current_content_sim_matrix,
        "content_movie_id_to_idx": current_content_movie_id_to_idx,
    }
    state.update(_build_rating_models(ratings_df))
    return state


# 函数说明：获取当前推荐引擎的状态快照。
def get_state():
    """Return one stable recommendation state snapshot."""
    with _state_lock:
        return {
            "movies": movies,
            "ratings": ratings,
            "tags": tags,
            "user_movie_matrix": user_movie_matrix,
            "item_sim_matrix": item_sim_matrix,
            "item_movie_id_to_idx": item_movie_id_to_idx,
            "svd": svd,
            "svd_pred_df": svd_pred_df,
            "content_sim_matrix": content_sim_matrix,
            "content_movie_id_to_idx": content_movie_id_to_idx,
        }


# 函数说明：后端启动时初始化推荐引擎缓存。
def initialize_recommender():
    """Load database data and initialize cached recommendation structures."""
    print("Initializing recommendation engine...")
    state = _load_full_state()
    _apply_state(state)
    print("Recommendation engine initialized.")


# 函数说明：全量刷新推荐引擎状态（电影 + 评分 + 内容模型）。
def refresh_all():
    """Rebuild full recommendation state after movie or rating changes."""
    print("Refreshing full recommendation engine state...")
    try:
        state = _load_full_state()
        _apply_state(state)
        print("Full recommendation engine refresh completed.")
        return True
    except Exception as exc:
        print(f"Full recommendation engine refresh failed: {str(exc)}")
        return False


# 函数说明：融合 ItemCF、SVD、内容分数，产出最终推荐列表。
def hybrid_recommend(
    user_id,
    top_n=10,
    state=None,
    content_seed_weights=None,
    exclude_movie_ids=None,
    preferred_genres="",
    era_preference="all",
):
    """Combine itemCF, SVD and content scores with lightweight preference weights."""
    state = state or get_state()
    movies_df = state["movies"]
    ratings_df = state["ratings"]
    user_movie_matrix_df = state["user_movie_matrix"]
    item_sim_matrix_arr = state["item_sim_matrix"]
    item_movie_id_to_idx_map = state["item_movie_id_to_idx"]
    svd_pred_df_local = state["svd_pred_df"]
    if len(movies_df) == 0:
        return []

    user_rating_count = len(ratings_df[ratings_df["user_id"] == user_id])

    if user_rating_count < 5:
        w_itemcf = 0.1
        w_svd = 0.1
        w_content = 0.8
    else:
        w_itemcf = 0.4
        w_svd = 0.4
        w_content = 0.2

    s_itemcf = pd.Series(0.0, index=movies_df["movie_id"], dtype=float)
    if user_id in user_movie_matrix_df.index and len(item_sim_matrix_arr) > 0:
        user_ratings = user_movie_matrix_df.loc[user_id]
        watched = user_ratings[user_ratings > 0]
        scores = np.zeros(item_sim_matrix_arr.shape[0])
        sim_sums = np.zeros(item_sim_matrix_arr.shape[0])
        for movie_id, rating in watched.items():
            if movie_id in item_movie_id_to_idx_map:
                idx = item_movie_id_to_idx_map[movie_id]
                scores += item_sim_matrix_arr[idx] * rating
                sim_sums += item_sim_matrix_arr[idx]
        sim_sums[sim_sums == 0] = 1
        s_itemcf = pd.Series(scores / sim_sums, index=user_movie_matrix_df.columns, dtype=float)
        s_itemcf = _normalize_score_series(s_itemcf)

    s_svd = pd.Series(0.0, index=movies_df["movie_id"], dtype=float)
    if user_id in svd_pred_df_local.index:
        s_svd = _normalize_score_series(svd_pred_df_local.loc[user_id].astype(float))

    if content_seed_weights is None:
        content_seed_weights = build_content_seed_weights(user_id, ratings_df)
    s_content = get_content_scores(content_seed_weights, state=state)

    final_scores = pd.Series(0.0, index=movies_df["movie_id"], dtype=float)
    for movie_id in movies_df["movie_id"]:
        score = 0.0
        if movie_id in s_itemcf.index:
            score += float(s_itemcf[movie_id]) * w_itemcf
        if movie_id in s_svd.index:
            score += float(s_svd[movie_id]) * w_svd
        if movie_id in s_content.index:
            score += float(s_content[movie_id]) * w_content
        final_scores[movie_id] = score

    final_scores = apply_preference_weights(
        final_scores,
        preferred_genres=preferred_genres,
        era_preference=era_preference,
        state=state,
    )

    if exclude_movie_ids is None:
        exclude_movie_ids = ratings_df[ratings_df["user_id"] == user_id]["movie_id"].tolist()
    final_scores = final_scores.drop(list(set(exclude_movie_ids)), errors="ignore")
    final_scores = final_scores[final_scores > 0]
    return final_scores.sort_values(ascending=False).head(top_n).index.tolist()


# 函数说明：仅刷新评分驱动的推荐模型。
def refresh_ratings():
    """Reload rating data and rebuild rating-dependent models."""
    print("Refreshing rating-based recommendation models...")
    try:
        state = _load_rating_only_state()
        _apply_state(state)
        print("Rating-based recommendation refresh completed.")
        return True
    except Exception as exc:
        print(f"Rating-based recommendation refresh failed: {str(exc)}")
        return False
