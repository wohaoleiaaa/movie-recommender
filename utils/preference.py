"""文件说明：偏好处理工具：统一类型偏好、年代偏好和序列化逻辑。"""

"""用户偏好与电影年代规则相关的通用工具。"""

from datetime import datetime
import re


NEW_MOVIE_WINDOW_YEARS = 5
OLD_MOVIE_WINDOW_YEARS = 15
EARLIEST_VALID_RELEASE_YEAR = 1888
VALID_ERA_PREFERENCES = {"new", "old", "all"}


# 返回当前年份
def get_current_year():
    return datetime.now().year


# 将偏好类型统一整理为以 | 分隔的字符串
def normalize_preferred_genres(raw_value):
    if raw_value is None:
        return ""
    # 如果raw_value是list, tuple, set类型其中一种就返回正确
    if isinstance(raw_value, (list, tuple, set)):
        items = raw_value # 原始数据
    # 如果不是，就强转成字符串，然后拆分
    else:
        text = str(raw_value).strip()
        if not text:
            return ""
        # 统一整理为以 | 分隔的字符串
        normalized_text = (
            text.replace("，", "|")
            .replace(",", "|")
            .replace("、", "|")
            .replace("/", "|")
        )
        items = normalized_text.split("|")

    normalized_items = [] # 空列表，准备装"通过检查"的类型
    seen = set() # 空集合，用来记"已经出现过哪些类型"
    for item in items:
        genre = str(item).strip()
        if not genre or genre in seen:
            continue
        seen.add(genre)
        normalized_items.append(genre)

    return "|".join(normalized_items)


# 把用|分割开的字符串变成列表
def split_preferred_genres(raw_value):
    """将偏好类型拆分为列表。"""
    normalized = normalize_preferred_genres(raw_value) # 清洗
    if not normalized:
        return []
    return [item for item in normalized.split("|") if item]

"""
规范年代偏好
value or "all"
value = "New"     → "New" or "all"    → "New"   （有值）
value = None      → None or "all"    → "all"    （用默认值）
value = ""        → "" or "all"      → "all"    （空字符串算 False）
"""
def normalize_era_preference(value):
    normalized = str(value or "all").strip().lower()
    if normalized not in VALID_ERA_PREFERENCES:
        return "all"
    return normalized


# 是否完成引导，并且统一为1或0
def normalize_onboarding_completed(value):
    if isinstance(value, bool):
        return 1 if value else 0

    if value in (1, "1"):
        return 1

    text = str(value or "").strip().lower()
    if text in {"true", "yes", "y"}:
        return 1
    return 0


# 返回前后端共用的年代划分说明。
def get_era_rule_meta(current_year=None): # 传了用传了的年份，不传用今年
    current_year = current_year or get_current_year()
    # 划定新老电影的界限
    new_release_year_min = current_year - NEW_MOVIE_WINDOW_YEARS
    old_release_year_max = current_year - OLD_MOVIE_WINDOW_YEARS

    return {
        "current_year": current_year,
        "new_within_years": NEW_MOVIE_WINDOW_YEARS,
        "old_before_years": OLD_MOVIE_WINDOW_YEARS,
        "new_release_year_min": new_release_year_min,
        "old_release_year_max": old_release_year_max,
        "middle_release_year_min": old_release_year_max + 1,
        "middle_release_year_max": new_release_year_min - 1,
        "new_description": f"近 {NEW_MOVIE_WINDOW_YEARS} 年上映",
        "old_description": f"{OLD_MOVIE_WINDOW_YEARS} 年前及更早上映",
    }


# 从年份或日期字符串中提取有效上映年份 release_value电影的上映日期
def extract_release_year(release_value, current_year=None):

    current_year = current_year or get_current_year()

    if release_value is None:
        return None
    # 将数字全都整理成int
    if isinstance(release_value, (int, float)):
        release_year = int(release_value)
    # 非数字统一当成字符串处理
    else:
        text = str(release_value).strip()
        if not text:
            return None
    # 在字符串里找年份 1800~2099的年份
        match = re.search(r"(18|19|20)\d{2}", text)
        if not match:
            return None
        release_year = int(match.group(0))
    # 世界最早的电影是1888，不能低于这个年份，未来的年份不能超过两年
    if release_year < EARLIEST_VALID_RELEASE_YEAR or release_year > current_year + 2:
        return None
    return release_year


# 按动态年份窗口将电影划分为 new / old / middle。
def classify_movie_era(release_value, current_year=None):

    current_year = current_year or get_current_year()
    # 获取上映年份
    release_year = extract_release_year(release_value, current_year=current_year)
    if release_year is None:
        return "middle"
    if release_year >= current_year - NEW_MOVIE_WINDOW_YEARS:
        return "new"
    if release_year <= current_year - OLD_MOVIE_WINDOW_YEARS:
        return "old"
    return "middle"


# 返回默认用户偏好
def build_default_user_preference():
    return {
        "preferred_genres": "",
        "era_preference": "all",
        "onboarding_completed": 0,
    }


# 将数据库记录整理为统一返回结构
def serialize_user_preference(row):
    default_value = build_default_user_preference()
    row = row or {}
    # 洗类型字符串
    # 数据库有值返回字符串，没值返回空字典
    preferred_genres = normalize_preferred_genres(
        row.get("preferred_genres", default_value["preferred_genres"])
    )
    # 洗年代偏好
    era_preference = normalize_era_preference(
        row.get("era_preference", default_value["era_preference"])
    )
    # 洗引导标记
    onboarding_completed = normalize_onboarding_completed(
        row.get("onboarding_completed", default_value["onboarding_completed"])
    )

    return {
        "preferred_genres": preferred_genres,
        "preferred_genres_list": split_preferred_genres(preferred_genres),
        "era_preference": era_preference,
        "onboarding_completed": onboarding_completed,
        "needs_onboarding": onboarding_completed == 0,
        "era_rule": get_era_rule_meta(),
    }


# 判断用户是否设置了可用于推荐加权的偏好
def has_active_preference(preference_data):
    # 拿到偏好
    preference = serialize_user_preference(preference_data)
    # 用户是否设置偏好
    return bool(
        preference["preferred_genres_list"] or preference["era_preference"] != "all"
    )
