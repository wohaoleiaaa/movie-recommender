<!-- 文件说明：前端页面组件：AllMovies 页面，负责对应业务页面的展示与交互。 -->
<template>
  <div class="all-movies-page">
    <PageContainer>
      <AppHeader
        :user="userInfo"
        active-path="/all"
        title="电影推荐"
        subtitle="所有"
        @logout="handleLogout"
      />

      <div class="page-stack" v-loading="loading">
        <section class="surface-panel library-search-panel">
          <div class="search-shell">
            <el-input
              v-model="keywordInput"
              class="library-search"
              placeholder="搜索电影 / 类型 / 导演 / 演员"
              clearable
              @input="handleKeywordInput"
              @focus="handleSearchFocus"
              @blur="handleSearchBlur"
              @keyup.enter="handleSearch"
              @clear="handleSearchClear"
            >
              <template #append>
                <el-button @click="handleSearch">
                  <el-icon><Search /></el-icon>
                  搜索
                </el-button>
              </template>
            </el-input>

            <div v-if="showSuggestionPanel" class="suggestion-panel">
              <div v-if="recentSearches.length" class="suggestion-section">
                <div class="suggestion-title">
                  <span>最近搜索</span>
                  <button type="button" @mousedown.prevent="clearRecentSearches">清空</button>
                </div>
                <div class="suggestion-list suggestion-list--compact">
                  <button
                    v-for="term in recentSearches"
                    :key="term"
                    type="button"
                    class="suggestion-pill"
                    @mousedown.prevent="selectRecentSearch(term)"
                  >
                    {{ term }}
                  </button>
                </div>
              </div>

              <div class="suggestion-section">
                <div class="suggestion-title">
                  <span>相关电影建议</span>
                  <small v-if="suggestionLoading">搜索中...</small>
                </div>
                <div v-if="searchSuggestions.length" class="suggestion-list">
                  <button
                    v-for="movie in searchSuggestions"
                    :key="movie.movie_id"
                    type="button"
                    class="suggestion-item"
                    @mousedown.prevent="selectMovieSuggestion(movie)"
                  >
                    <span>{{ movie.title }}</span>
                    <small>{{ formatMovieMeta(movie) }}</small>
                  </button>
                </div>
                <p v-else class="suggestion-empty">
                  {{ keywordInput.trim() ? '暂无相关电影，可以直接搜索当前关键词。' : '输入片名、类型、导演或演员后显示建议。' }}
                </p>
              </div>
            </div>
          </div>
        </section>

        <section class="surface-panel section-shell filter-panel">
          <div class="filter-head">
            <div class="filter-copy">
              <h3>筛选电影</h3>
              <p>多选类型时需同时满足，适合快速缩小电影范围。</p>
            </div>
            <el-button plain @click="resetFilters">
              <el-icon><RefreshRight /></el-icon>
              重置
            </el-button>
          </div>

          <div class="genre-filter">
            <div class="filter-row-title">
              <div class="filter-row-copy">
                <span>类型</span>
                <small>多选类型时需同时满足</small>
              </div>
              <el-button
                v-if="hasGenreOverflow"
                text
                class="expand-button"
                @click="genreExpanded = !genreExpanded"
              >
                {{ genreExpanded ? '收起' : '展开全部' }}
              </el-button>
            </div>
            <div class="genre-chip-row" :class="{ 'genre-chip-row--expanded': genreExpanded }">
              <button
                v-for="genre in genres"
                :key="genre"
                type="button"
                class="genre-chip"
                :class="{ 'genre-chip--active': selectedGenres.includes(genre) }"
                @click="toggleGenre(genre)"
              >
                {{ genre }}
              </button>
            </div>
          </div>

          <div class="filter-controls-row">
            <div class="filter-control">
              <span class="filter-label">上映年份</span>
              <div class="range-row">
                <el-input-number
                  v-model="yearMin"
                  :min="1900"
                  :max="currentYear"
                  placeholder="最小年份"
                  controls-position="right"
                />
                <span>至</span>
                <el-input-number
                  v-model="yearMax"
                  :min="1900"
                  :max="currentYear"
                  placeholder="最大年份"
                  controls-position="right"
                />
              </div>
            </div>

            <div class="filter-control">
              <span class="filter-label">平均评分</span>
              <div class="range-row">
                <el-input-number
                  v-model="ratingMin"
                  :min="0"
                  :max="10"
                  :step="0.5"
                  :precision="1"
                  placeholder="最低评分"
                  controls-position="right"
                />
                <span>至</span>
                <el-input-number
                  v-model="ratingMax"
                  :min="0"
                  :max="10"
                  :step="0.5"
                  :precision="1"
                  placeholder="最高评分"
                  controls-position="right"
                />
              </div>
            </div>

            <div class="filter-control">
              <span class="filter-label">排序</span>
              <el-select v-model="sortMode" class="sort-select" placeholder="排序">
                <el-option
                  v-for="option in sortOptions"
                  :key="option.value"
                  :label="option.label"
                  :value="option.value"
                />
              </el-select>
            </div>

            <el-button type="primary" class="apply-filter-button" @click="applyFilters">
              应用筛选
            </el-button>
          </div>

          <div class="filter-summary">
            {{ filterSummaryText }}
          </div>
        </section>

        <section class="surface-panel section-shell">
          <SectionHeader
            title="所有电影"
            :subtitle="`当前共找到 ${movieTotal} 部电影`"
          />

          <div v-if="movies.length" class="movie-grid">
            <MovieCard
              v-for="movie in movies"
              :key="movie.movie_id"
              :movie="movie"
              badge="电影库"
              @select="goToMovie(movie.movie_id)"
            />
          </div>

          <EmptyState
            v-else
            mark="空"
            title="没有找到符合当前条件的电影"
            description="请尝试调整关键词、类型、年份或评分区间。"
            action-text="重置筛选"
            @action="resetFilters"
          />

          <div v-if="movieTotal > pageSize" class="pagination-wrap">
            <el-pagination
              v-model:current-page="page"
              :total="movieTotal"
              :page-size="pageSize"
              layout="prev, pager, next, jumper, total"
              @current-change="getMovies"
            />
          </div>
        </section>
      </div>
    </PageContainer>
  </div>
</template>

<script>
export default {
  name: 'AllMoviesView'
}
</script>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { RefreshRight, Search } from '@element-plus/icons-vue'
import EmptyState from '../components/common/EmptyState.vue'
import SectionHeader from '../components/common/SectionHeader.vue'
import AppHeader from '../components/layout/AppHeader.vue'
import PageContainer from '../components/layout/PageContainer.vue'
import MovieCard from '../components/movie/MovieCard.vue'
import request from '../utils/request'
import { loadUserInfo } from '../utils/auth'

const router = useRouter()
const RECENT_SEARCH_KEY = 'movieLibraryRecentSearches'

const userInfo = ref({})
const loading = ref(false)
const keywordInput = ref('')
const keyword = ref('')
const genres = ref([])
const selectedGenres = ref([])
const genreExpanded = ref(false)
const yearMin = ref(null)
const yearMax = ref(null)
const ratingMin = ref(null)
const ratingMax = ref(null)
const sortMode = ref('hot')
const movies = ref([])
const movieTotal = ref(0)
const page = ref(1)
const pageSize = 24
const currentYear = new Date().getFullYear()

const suggestionPanelVisible = ref(false)
const suggestionLoading = ref(false)
const searchSuggestions = ref([])
const recentSearches = ref([])
let suggestionTimer = null

const sortOptions = [
  { label: '热门优先', value: 'hot' },
  { label: '评分优先', value: 'rating' },
  { label: '最新入库', value: 'latest' },
  { label: '随机浏览', value: 'random' }
]

const hasGenreOverflow = computed(() => genres.value.length > 14)

const sortLabel = computed(() => {
  return sortOptions.find(item => item.value === sortMode.value)?.label || '热门优先'
})

const filterSummaryText = computed(() => {
  const parts = []
  if (keyword.value) parts.push(`关键词：${keyword.value}`)
  if (selectedGenres.value.length) parts.push(`类型：${selectedGenres.value.join(' + ')}`)
  if (yearMin.value || yearMax.value) {
    parts.push(`年份：${yearMin.value || '不限'}-${yearMax.value || '不限'}`)
  }
  if (ratingMin.value != null || ratingMax.value != null) {
    parts.push(`评分：${ratingMin.value ?? '不限'}-${ratingMax.value ?? '不限'}分`)
  }
  parts.push(`排序：${sortLabel.value}`)

  return parts.length > 1 ? `已筛选：${parts.join(' · ')}` : `已筛选：全部电影 · ${parts[0]}`
})

const showSuggestionPanel = computed(() => {
  return (
    suggestionPanelVisible.value &&
    (recentSearches.value.length > 0 ||
      keywordInput.value.trim() ||
      searchSuggestions.value.length > 0 ||
      suggestionLoading.value)
  )
})

// 函数说明：处理「readRecentSearches」相关逻辑。
const readRecentSearches = () => {
  try {
    const saved = JSON.parse(localStorage.getItem(RECENT_SEARCH_KEY) || '[]')
    return Array.isArray(saved) ? saved.slice(0, 6) : []
  } catch (error) {
    return []
  }
}

const saveRecentSearches = list => {
  recentSearches.value = list.slice(0, 6)
  localStorage.setItem(RECENT_SEARCH_KEY, JSON.stringify(recentSearches.value))
}

const rememberSearch = term => {
  const next = (term || '').trim()
  if (!next) return

  const updated = [next, ...recentSearches.value.filter(item => item !== next)]
  saveRecentSearches(updated)
}

// 函数说明：处理「clearRecentSearches」相关逻辑。
const clearRecentSearches = () => {
  saveRecentSearches([])
}

// 函数说明：处理「buildParams」相关逻辑。
const buildParams = () => {
  const params = {
    page: page.value,
    page_size: pageSize,
    sort: sortMode.value
  }

  if (keyword.value) params.keyword = keyword.value
  if (selectedGenres.value.length) params.genre = selectedGenres.value.join(',')
  if (yearMin.value) params.year_min = yearMin.value
  if (yearMax.value) params.year_max = yearMax.value
  if (ratingMin.value != null) params.rating_min = ratingMin.value
  if (ratingMax.value != null) params.rating_max = ratingMax.value

  return params
}

// 函数说明：处理「getGenres」相关逻辑。
const getGenres = async () => {
  try {
    const res = await request.get('/movie/genres')
    if (res.code === 200) {
      genres.value = res.data || []
    }
  } catch (error) {
    console.error('获取电影类型失败', error)
  }
}

// 函数说明：处理「getMovies」相关逻辑。
const getMovies = async (targetPage = page.value) => {
  page.value = targetPage
  loading.value = true
  try {
    const res = await request.get('/movie/list', {
      params: buildParams()
    })
    if (res.code === 200) {
      movies.value = res.data.list || []
      movieTotal.value = res.data.total || 0
    } else {
      ElMessage.error(res.msg || '获取电影库失败')
    }
  } catch (error) {
    console.error('获取电影库失败', error)
    ElMessage.error('获取电影库失败')
  } finally {
    loading.value = false
  }
}

const fetchSearchSuggestions = async value => {
  const nextKeyword = value.trim()
  if (!nextKeyword) {
    searchSuggestions.value = []
    suggestionLoading.value = false
    return
  }

  suggestionLoading.value = true
  try {
    const res = await request.get('/movie/list', {
      params: {
        keyword: nextKeyword,
        page: 1,
        page_size: 5,
        sort: 'hot'
      }
    })

    if (keywordInput.value.trim() !== nextKeyword) return
    searchSuggestions.value = res.code === 200 ? res.data.list || [] : []
  } catch (error) {
    if (keywordInput.value.trim() === nextKeyword) {
      searchSuggestions.value = []
    }
  } finally {
    if (keywordInput.value.trim() === nextKeyword) {
      suggestionLoading.value = false
    }
  }
}

const handleKeywordInput = value => {
  suggestionPanelVisible.value = true
  if (suggestionTimer) {
    clearTimeout(suggestionTimer)
  }

  const nextKeyword = (value || '').trim()
  if (!nextKeyword) {
    searchSuggestions.value = []
    suggestionLoading.value = false
    return
  }

  suggestionLoading.value = true
  suggestionTimer = setTimeout(() => {
    fetchSearchSuggestions(nextKeyword)
  }, 250)
}

// 函数说明：处理「handleSearchFocus」相关逻辑。
const handleSearchFocus = () => {
  suggestionPanelVisible.value = true
  const nextKeyword = keywordInput.value.trim()
  if (nextKeyword && !searchSuggestions.value.length) {
    fetchSearchSuggestions(nextKeyword)
  }
}

// 函数说明：处理「handleSearchBlur」相关逻辑。
const handleSearchBlur = () => {
  window.setTimeout(() => {
    suggestionPanelVisible.value = false
  }, 120)
}

// 函数说明：处理「handleSearch」相关逻辑。
const handleSearch = () => {
  keyword.value = keywordInput.value.trim()
  rememberSearch(keyword.value)
  suggestionPanelVisible.value = false
  page.value = 1
  getMovies(1)
}

// 函数说明：处理「handleSearchClear」相关逻辑。
const handleSearchClear = () => {
  keywordInput.value = ''
  keyword.value = ''
  searchSuggestions.value = []
  suggestionPanelVisible.value = false
  page.value = 1
  getMovies(1)
}

const selectRecentSearch = term => {
  keywordInput.value = term
  keyword.value = term
  rememberSearch(term)
  suggestionPanelVisible.value = false
  page.value = 1
  getMovies(1)
}

const selectMovieSuggestion = movie => {
  rememberSearch(movie.title)
  suggestionPanelVisible.value = false
  router.push(`/movie/${movie.movie_id}`)
}

// 函数说明：处理「validateFilters」相关逻辑。
const validateFilters = () => {
  if (yearMin.value && yearMax.value && yearMin.value > yearMax.value) {
    ElMessage.warning('最小年份不能大于最大年份')
    return false
  }
  if (ratingMin.value != null && ratingMax.value != null && ratingMin.value > ratingMax.value) {
    ElMessage.warning('最低评分不能大于最高评分')
    return false
  }
  return true
}

// 函数说明：处理「applyFilters」相关逻辑。
const applyFilters = () => {
  if (!validateFilters()) return
  keyword.value = keywordInput.value.trim()
  rememberSearch(keyword.value)
  suggestionPanelVisible.value = false
  page.value = 1
  getMovies(1)
}

// 函数说明：处理「resetFilters」相关逻辑。
const resetFilters = () => {
  keywordInput.value = ''
  keyword.value = ''
  selectedGenres.value = []
  genreExpanded.value = false
  yearMin.value = null
  yearMax.value = null
  ratingMin.value = null
  ratingMax.value = null
  sortMode.value = 'hot'
  searchSuggestions.value = []
  suggestionPanelVisible.value = false
  page.value = 1
  getMovies(1)
}

const toggleGenre = genre => {
  if (selectedGenres.value.includes(genre)) {
    selectedGenres.value = selectedGenres.value.filter(item => item !== genre)
  } else {
    selectedGenres.value = [...selectedGenres.value, genre]
  }
}

const formatReleaseYear = movie => {
  const releaseDate = String(movie.release_date || '').trim()
  return releaseDate ? releaseDate.slice(0, 4) : ''
}

const formatMovieMeta = movie => {
  const pieces = []
  const year = formatReleaseYear(movie)
  const genreText = String(movie.genres || '')
    .split('|')
    .map(item => item.trim())
    .filter(Boolean)
    .slice(0, 2)
    .join(' / ')

  if (year) pieces.push(year)
  if (genreText) pieces.push(genreText)
  const rating = Number(movie.avg_rating)
  if (Number.isFinite(rating)) pieces.push(`${rating.toFixed(1)}分`)

  return pieces.join(' · ') || '电影库'
}

const goToMovie = movieId => {
  router.push(`/movie/${movieId}`)
}

// 函数说明：处理「handleLogout」相关逻辑。
const handleLogout = () => {
  request.post('/user/logout').finally(() => {
    localStorage.removeItem('userInfo')
    ElMessage.success('已退出登录')
    router.push('/login')
  })
}

onMounted(async () => {
  recentSearches.value = readRecentSearches()

  const user = await loadUserInfo()
  if (!user) {
    ElMessage.error('请先登录')
    router.push('/login')
    return
  }

  userInfo.value = user
  await Promise.all([getGenres(), getMovies()])
})

onBeforeUnmount(() => {
  if (suggestionTimer) {
    clearTimeout(suggestionTimer)
  }
})
</script>

<style scoped>
.page-stack {
  display: grid;
  gap: 22px;
  margin-top: 24px;
}

.library-search-panel {
  position: relative;
  z-index: 4;
  padding: 18px;
}

.search-shell {
  position: relative;
  width: min(100%, 760px);
}

.library-search {
  width: 100%;
}

.library-search :deep(.el-input__wrapper),
.library-search :deep(.el-input-group__append) {
  min-height: 50px;
}

.library-search :deep(.el-input-group__append) {
  padding: 0 20px;
  background: var(--color-primary);
  border-color: var(--color-primary);
  color: #fff;
}

.library-search :deep(.el-input-group__append .el-button) {
  color: #fff;
  font-weight: 600;
}

.suggestion-panel {
  position: absolute;
  top: calc(100% + 10px);
  left: 0;
  right: 0;
  z-index: 30;
  display: grid;
  gap: 14px;
  padding: 14px;
  border: 1px solid rgba(22, 107, 117, 0.12);
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.96);
  box-shadow: 0 24px 50px rgba(31, 43, 54, 0.13);
  backdrop-filter: blur(16px);
}

.suggestion-section {
  display: grid;
  gap: 10px;
}

.suggestion-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  color: var(--color-text-soft);
  font-size: 13px;
}

.suggestion-title span {
  font-weight: 600;
  color: var(--color-primary-strong);
}

.suggestion-title button {
  border: 0;
  background: transparent;
  color: var(--color-text-faint);
  cursor: pointer;
}

.suggestion-list {
  display: grid;
  gap: 8px;
}

.suggestion-list--compact {
  display: flex;
  flex-wrap: wrap;
}

.suggestion-pill,
.suggestion-item {
  border: 1px solid rgba(22, 107, 117, 0.12);
  background: rgba(247, 251, 251, 0.86);
  color: var(--color-text);
  cursor: pointer;
  transition: border-color 0.2s ease, background 0.2s ease, transform 0.2s ease;
}

.suggestion-pill {
  padding: 7px 12px;
  border-radius: 999px;
}

.suggestion-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  min-height: 42px;
  padding: 9px 12px;
  border-radius: 14px;
  text-align: left;
}

.suggestion-item span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: 600;
}

.suggestion-item small {
  flex: 0 0 auto;
  color: var(--color-text-faint);
}

.suggestion-pill:hover,
.suggestion-item:hover {
  transform: translateY(-1px);
  border-color: rgba(22, 107, 117, 0.28);
  background: var(--color-primary-soft);
}

.suggestion-empty {
  margin: 0;
  padding: 10px 12px;
  border-radius: 14px;
  background: rgba(247, 251, 251, 0.76);
  color: var(--color-text-faint);
  font-size: 13px;
}

.filter-panel {
  display: grid;
  gap: 18px;
}

.filter-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.filter-copy {
  display: grid;
  gap: 8px;
}

.filter-copy h3 {
  margin: 0;
  font-family: var(--font-base);
  font-size: clamp(18px, 1.45vw, 24px);
  line-height: 1.2;
  font-weight: 500;
  color: var(--color-primary-strong);
}

.filter-copy p {
  margin: 0;
  color: var(--color-text-soft);
}

.genre-filter {
  padding: 14px;
  border: 1px solid rgba(22, 107, 117, 0.1);
  border-radius: 18px;
  background: rgba(247, 251, 251, 0.7);
}

.filter-row-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.filter-row-copy {
  display: flex;
  align-items: baseline;
  gap: 10px;
  flex-wrap: wrap;
}

.filter-row-copy span,
.filter-label {
  color: var(--color-primary-strong);
  font-size: 13px;
  font-weight: 600;
}

.filter-row-copy small {
  color: var(--color-text-faint);
}

.expand-button {
  color: var(--color-primary);
}

.genre-chip-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  max-height: 80px;
  overflow: hidden;
  transition: max-height 0.24s ease;
}

.genre-chip-row--expanded {
  max-height: none;
}

.genre-chip {
  border: 1px solid rgba(22, 107, 117, 0.16);
  min-height: 34px;
  padding: 7px 13px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.78);
  color: var(--color-text-soft);
  cursor: pointer;
  transition: background 0.2s ease, color 0.2s ease, border-color 0.2s ease, transform 0.2s ease;
}

.genre-chip:hover,
.genre-chip--active {
  transform: translateY(-1px);
  border-color: rgba(22, 107, 117, 0.42);
  background: var(--color-primary-soft);
  color: var(--color-primary-strong);
}

.genre-chip--active {
  font-weight: 600;
}

.filter-controls-row {
  display: grid;
  grid-template-columns: minmax(260px, 1fr) minmax(260px, 1fr) minmax(170px, 0.62fr) auto;
  gap: 14px;
  align-items: end;
}

.filter-control {
  display: grid;
  gap: 9px;
  min-width: 0;
}

.range-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
  align-items: center;
  gap: 9px;
}

.range-row span {
  color: var(--color-text-faint);
}

.range-row :deep(.el-input-number),
.sort-select {
  width: 100%;
}

.range-row :deep(.el-input__wrapper),
.sort-select :deep(.el-select__wrapper) {
  min-height: 40px;
}

.apply-filter-button {
  min-width: 128px;
  min-height: 40px;
  font-weight: 600;
}

.filter-summary {
  min-height: 42px;
  display: flex;
  align-items: center;
  padding: 10px 14px;
  border-radius: 15px;
  background: rgba(22, 107, 117, 0.08);
  color: var(--color-primary-strong);
  line-height: 1.6;
}

.movie-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 18px;
}

.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 28px;
}

@media (max-width: 1180px) {
  .filter-controls-row {
    grid-template-columns: 1fr 1fr;
  }

  .apply-filter-button {
    justify-self: start;
  }
}

@media (max-width: 960px) {
  .movie-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 767px) {
  .filter-head,
  .suggestion-item {
    align-items: stretch;
    flex-direction: column;
  }

  .filter-controls-row,
  .range-row {
    grid-template-columns: 1fr;
  }

  .suggestion-item small {
    flex: initial;
  }

  .movie-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
