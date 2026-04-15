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
          <el-input
            v-model="keywordInput"
            class="library-search"
            placeholder="搜索电影 / 类型 / 导演 / 演员"
            clearable
            @keyup.enter="handleSearch"
            @clear="handleSearch"
          >
            <template #append>
              <el-button @click="handleSearch">
                <el-icon><Search /></el-icon>
              </el-button>
            </template>
          </el-input>
        </section>

        <section class="surface-panel section-shell filter-panel">
          <SectionHeader
            title="筛选电影"
            :subtitle="activeFilterText"
          >
            <template #action>
              <el-button plain @click="resetFilters">
                <el-icon><RefreshRight /></el-icon>
                重置
              </el-button>
            </template>
          </SectionHeader>

          <div class="filter-grid">
            <div class="filter-group filter-group--genres">
              <span class="filter-label">类型</span>
              <div class="genre-chip-row">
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

            <div class="filter-group">
              <span class="filter-label">上映年份</span>
              <div class="range-row">
                <el-input-number v-model="yearMin" :min="1900" :max="currentYear" placeholder="最小年份" controls-position="right" />
                <span>至</span>
                <el-input-number v-model="yearMax" :min="1900" :max="currentYear" placeholder="最大年份" controls-position="right" />
              </div>
            </div>

            <div class="filter-group">
              <span class="filter-label">平均评分</span>
              <div class="range-row">
                <el-input-number v-model="ratingMin" :min="0" :max="10" :step="0.5" :precision="1" placeholder="最低评分" controls-position="right" />
                <span>至</span>
                <el-input-number v-model="ratingMax" :min="0" :max="10" :step="0.5" :precision="1" placeholder="最高评分" controls-position="right" />
              </div>
            </div>

            <div class="filter-submit">
              <el-button type="primary" @click="applyFilters">应用筛选</el-button>
            </div>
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
import { computed, onMounted, ref } from 'vue'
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

const userInfo = ref({})
const loading = ref(false)
const keywordInput = ref('')
const keyword = ref('')
const genres = ref([])
const selectedGenres = ref([])
const yearMin = ref(null)
const yearMax = ref(null)
const ratingMin = ref(null)
const ratingMax = ref(null)
const movies = ref([])
const movieTotal = ref(0)
const page = ref(1)
const pageSize = 24
const currentYear = new Date().getFullYear()

const hasActiveFilters = computed(() => {
  return Boolean(
    keyword.value ||
      selectedGenres.value.length ||
      yearMin.value ||
      yearMax.value ||
      ratingMin.value != null ||
      ratingMax.value != null
  )
})

const activeFilterText = computed(() => {
  if (!hasActiveFilters.value) return '浏览完整电影库，或通过关键词和条件快速缩小范围。'
  return '当前正在按关键词、类型、年份或评分条件筛选。'
})

const buildParams = () => {
  const params = {
    page: page.value,
    page_size: pageSize,
    sort: 'hot'
  }

  if (keyword.value) params.keyword = keyword.value
  if (selectedGenres.value.length) params.genre = selectedGenres.value.join(',')
  if (yearMin.value) params.year_min = yearMin.value
  if (yearMax.value) params.year_max = yearMax.value
  if (ratingMin.value != null) params.rating_min = ratingMin.value
  if (ratingMax.value != null) params.rating_max = ratingMax.value

  return params
}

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

const handleSearch = () => {
  keyword.value = keywordInput.value.trim()
  page.value = 1
  getMovies(1)
}

const applyFilters = () => {
  page.value = 1
  getMovies(1)
}

const resetFilters = () => {
  keywordInput.value = ''
  keyword.value = ''
  selectedGenres.value = []
  yearMin.value = null
  yearMax.value = null
  ratingMin.value = null
  ratingMax.value = null
  page.value = 1
  getMovies(1)
}

const toggleGenre = genre => {
  if (selectedGenres.value.includes(genre)) {
    selectedGenres.value = selectedGenres.value.filter(item => item !== genre)
  } else {
    selectedGenres.value = [...selectedGenres.value, genre]
  }
  applyFilters()
}

const goToMovie = movieId => {
  router.push(`/movie/${movieId}`)
}

const handleLogout = () => {
  request.post('/user/logout').finally(() => {
    localStorage.removeItem('userInfo')
    ElMessage.success('已退出登录')
    router.push('/login')
  })
}

onMounted(async () => {
  const user = await loadUserInfo()
  if (!user) {
    ElMessage.error('请先登录')
    router.push('/login')
    return
  }

  userInfo.value = user
  await Promise.all([getGenres(), getMovies()])
})
</script>

<style scoped>
.page-stack {
  display: grid;
  gap: 24px;
  margin-top: 24px;
}

.library-search-panel {
  padding: 18px;
}

.library-search {
  width: min(100%, 720px);
}

.filter-panel {
  display: grid;
}

.filter-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(280px, 0.8fr) minmax(280px, 0.8fr) auto;
  gap: 18px;
  align-items: end;
}

.filter-group {
  display: grid;
  gap: 10px;
}

.filter-label {
  color: var(--color-text-soft);
  font-size: 13px;
}

.genre-chip-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  max-height: 112px;
  overflow: auto;
  padding-right: 4px;
}

.genre-chip {
  border: 1px solid rgba(22, 107, 117, 0.14);
  min-height: 32px;
  padding: 6px 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.72);
  color: var(--color-text-soft);
  cursor: pointer;
  transition: background 0.2s ease, color 0.2s ease, border-color 0.2s ease;
}

.genre-chip:hover,
.genre-chip--active {
  border-color: rgba(22, 107, 117, 0.35);
  background: var(--color-primary-soft);
  color: var(--color-primary-strong);
}

.range-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
  align-items: center;
  gap: 10px;
}

.range-row span {
  color: var(--color-text-faint);
}

.filter-submit {
  display: flex;
  justify-content: flex-end;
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
  .filter-grid {
    grid-template-columns: 1fr 1fr;
  }

  .filter-group--genres,
  .filter-submit {
    grid-column: 1 / -1;
  }

  .filter-submit {
    justify-content: flex-start;
  }
}

@media (max-width: 960px) {
  .movie-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 767px) {
  .filter-grid,
  .range-row {
    grid-template-columns: 1fr;
  }

  .movie-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
