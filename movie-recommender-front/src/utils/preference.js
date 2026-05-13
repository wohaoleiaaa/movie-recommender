// 文件说明：前端偏好工具：处理偏好数据标准化与接口调用。

import request from './request'

// 函数说明：处理「buildDefaultEraRule」相关逻辑。
const buildDefaultEraRule = () => {
  const currentYear = new Date().getFullYear()
  return {
    current_year: currentYear,
    new_within_years: 5,
    old_before_years: 15,
    new_release_year_min: currentYear - 5,
    old_release_year_max: currentYear - 15,
    middle_release_year_min: currentYear - 14,
    middle_release_year_max: currentYear - 6,
    new_description: '近 5 年上映',
    old_description: '15 年前及更早上映'
  }
}

export const DEFAULT_PREFERENCE = {
  preferred_genres: '',
  preferred_genres_list: [],
  era_preference: 'all',
  onboarding_completed: 0,
  needs_onboarding: true,
  era_rule: buildDefaultEraRule()
}

const normalizePreferredGenres = value => {
  if (Array.isArray(value)) {
    return value.map(item => String(item || '').trim()).filter(Boolean).join('|')
  }

  const text = String(value || '').trim()
  if (!text) return ''
  return text
    .replace(/，/g, '|')
    .replace(/,/g, '|')
    .replace(/、/g, '|')
    .replace(/\//g, '|')
    .split('|')
    .map(item => item.trim())
    .filter(Boolean)
    .filter((item, index, list) => list.indexOf(item) === index)
    .join('|')
}

const splitPreferredGenres = value => {
  const normalized = normalizePreferredGenres(value)
  return normalized ? normalized.split('|') : []
}

export const normalizePreference = data => {
  const preferredGenres = normalizePreferredGenres(
    data?.preferred_genres_list?.length ? data.preferred_genres_list : data?.preferred_genres
  )
  const onboardingCompleted = Number(data?.onboarding_completed) === 1 ? 1 : 0

  return {
    preferred_genres: preferredGenres,
    preferred_genres_list: splitPreferredGenres(preferredGenres),
    era_preference: ['new', 'old', 'all'].includes(data?.era_preference)
      ? data.era_preference
      : 'all',
    onboarding_completed: onboardingCompleted,
    needs_onboarding: data?.needs_onboarding ?? onboardingCompleted === 0,
    era_rule: {
      ...buildDefaultEraRule(),
      ...(data?.era_rule || {})
    }
  }
}

// 函数说明：处理「getUserPreference」相关逻辑。
export const getUserPreference = async () => {
  const res = await request.get('/user/preference')
  if (res.code !== 200) {
    throw new Error(res.msg || '获取用户偏好失败')
  }
  return normalizePreference(res.data)
}

export const saveUserPreference = async payload => {
  const res = await request.post('/user/preference', {
    preferred_genres: normalizePreferredGenres(
      Array.isArray(payload?.preferred_genres_list) ? payload.preferred_genres_list : payload?.preferred_genres
    ),
    era_preference: payload?.era_preference || 'all',
    onboarding_completed: Number(payload?.onboarding_completed) === 1 ? 1 : 0
  })

  if (res.code !== 200) {
    throw new Error(res.msg || '保存用户偏好失败')
  }

  return normalizePreference(res.data)
}

export const buildEraHintText = eraRule => {
  const normalizedRule = {
    ...buildDefaultEraRule(),
    ...(eraRule || {})
  }
  return `新电影：${normalizedRule.new_description}；老电影：${normalizedRule.old_description}`
}
