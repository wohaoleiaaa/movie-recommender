<template>
  <div class="home-page">
    <PageContainer>
      <AppHeader
        :user="userInfo"
        active-path="/home"
        title="电影推荐"
        subtitle="发现"
        @logout="handleLogout"
      />

      <div class="page-stack" v-loading="loading">
        <HeroBanner
          eyebrow="电影推荐首页"
          :title="greetingTitle"
          description=""
          :metrics="heroMetrics"
        >
          <template #actions>
            <div class="hero-primary">
              <div class="hero-search">
                <el-input
                  v-model="searchKeyword"
                  placeholder="搜索电影、导演或关键词"
                  @keyup.enter="handleSearchButtonClick"
                  @clear="handleClearSearch"
                  clearable
                />
                <el-button type="primary" @click="handleSearchButtonClick">搜索电影</el-button>
              </div>
            </div>
          </template>

          <template #aside>
            <section class="hero-carousel-card">
              <div class="hero-carousel-card__head">
                <div>
                  <span>今日推荐</span>
                </div>
                <el-button plain :disabled="!canRefreshHeroBatch" @click="refreshHeroBatch">换一批</el-button>
              </div>

              <div v-if="heroBatchMovies.length" class="hero-reco-row">
                <article v-for="movie in heroBatchMovies" :key="movie.movie_id" class="hero-reco-tile" @click="goToMovie(movie.movie_id)">
                  <img v-if="movie.poster_url" :src="movie.poster_url" :alt="movie.title" />
                  <div v-else class="hero-reco-tile__placeholder">{{ movie.title?.slice(0, 2) || '电影' }}</div>

                  <div class="hero-reco-tile__copy">
                    <h3>{{ movie.title }}</h3>
                    <p>{{ formatGenres(movie.genres) }}</p>
                    <div class="hero-reco-tile__meta">
                      <span>{{ movie.release_date || '年份未知' }}</span>
                      <strong>{{ movie.avg_rating || '暂无' }}</strong>
                    </div>
                  </div>
                </article>
              </div>

              <div v-else class="hero-carousel-card__empty">正在为你准备推荐内容...</div>
            </section>
          </template>
        </HeroBanner>

        <section v-if="searchHasSearched" class="page-section surface-panel section-shell">
          <SectionHeader
            eyebrow="搜索结果"
            :title="`找到 ${searchTotal} 部相关电影`"
            subtitle="先从结果里点进详情页评分或收藏，系统会更快学会你的口味。"
          >
            <template #action>
              <el-button plain @click="handleClearSearch">清空搜索</el-button>
            </template>
          </SectionHeader>

          <div v-if="searchResults.length > 0" class="movie-grid">
            <MovieCard
              v-for="movie in searchResults"
              :key="movie.movie_id"
              :movie="movie"
              badge="搜索命中"
              @select="goToMovie(movie.movie_id)"
            />
          </div>

          <EmptyState
            v-else
            mark="?"
            title="没有找到匹配结果"
            :description="`没有找到与“${searchKeyword}”相关的电影，建议换个关键词，或直接浏览热门电影。`"
            action-text="清空并返回"
            @action="handleClearSearch"
          />

          <div v-if="searchTotal > searchPageSize" class="pagination-wrap">
            <el-pagination
              v-model:current-page="searchPage"
              :page-size="searchPageSize"
              :total="searchTotal"
              layout="prev, pager, next"
              @current-change="handleSearchPageChange"
            />
          </div>
        </section>

        <template v-else>
          <section v-if="forYouMovies.length" class="page-section surface-panel section-shell">
            <SectionHeader
              eyebrow="为你推荐"
              title="最近适合你看的电影"
              subtitle="这批电影来自你的个性化推荐结果，可作为你今晚的优先候选。"
            >
              <template #action>
                <el-button plain @click="router.push('/recommend')">查看更多推荐</el-button>
              </template>
            </SectionHeader>

            <div class="movie-grid">
              <MovieCard
                v-for="movie in forYouMovies"
                :key="movie.movie_id"
                :movie="movie"
                badge="为你推荐"
                @select="goToMovie(movie.movie_id)"
              />
            </div>
          </section>

          <section class="page-section surface-panel section-shell">
            <SectionHeader
              eyebrow="热门电影"
              title="大家都在看"
              subtitle="先从高热度内容开始，再决定今晚看什么。"
            >
              <template #action>
                <el-button plain @click="router.push('/recommend')">看个性推荐</el-button>
              </template>
            </SectionHeader>

            <div class="movie-grid">
              <MovieCard
                v-for="movie in hotMovies"
                :key="movie.movie_id"
                :movie="movie"
                badge="热门"
                @select="goToMovie(movie.movie_id)"
              />
            </div>
          </section>

          <section class="page-section surface-panel section-shell">
            <SectionHeader
              eyebrow="最新入库"
              title="最近新加入的电影"
              subtitle="如果你想看点更新鲜的内容，可以从这里继续探索。"
            />

            <div class="movie-grid">
              <MovieCard
                v-for="movie in newMovies"
                :key="movie.movie_id"
                :movie="movie"
                badge="新入库"
                @select="goToMovie(movie.movie_id)"
              />
            </div>
          </section>
        </template>
      </div>
    </PageContainer>
  </div>
</template>

<script>
export default {
  name: 'HomeView'
}
</script>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AppHeader from '../components/layout/AppHeader.vue'
import HeroBanner from '../components/layout/HeroBanner.vue'
import PageContainer from '../components/layout/PageContainer.vue'
import EmptyState from '../components/common/EmptyState.vue'
import SectionHeader from '../components/common/SectionHeader.vue'
import MovieCard from '../components/movie/MovieCard.vue'
import request from '../utils/request'
import { loadUserInfo } from '../utils/auth'

const router = useRouter()

const userInfo = ref({})
const loading = ref(true)
const searchKeyword = ref('')
const searchResults = ref([])
const searchTotal = ref(0)
const searchPage = ref(1)
const searchPageSize = 20
const searchHasSearched = ref(false)
const hotMovies = ref([])
const newMovies = ref([])
const recommendPreview = ref([])
const heroBatchMovies = ref([])
const stats = ref({})
const currentHour = ref(new Date().getHours())
let hourTimer = null

const userSignalCount = computed(
  () => (stats.value.rating_count || 0) + (stats.value.favorite_count || 0) + (stats.value.history_count || 0)
)

const heroMetrics = computed(() => [
  { value: recommendPreview.value.length || 0, label: '个性推荐候选' },
  { value: hotMovies.value.length || 0, label: '热门电影' },
  { value: userSignalCount.value || 0, label: '画像信号' }
])

const heroBatchSource = computed(() => {
  if (recommendPreview.value.length >= 5) return recommendPreview.value
  return hotMovies.value
})

const canRefreshHeroBatch = computed(() => heroBatchSource.value.length > 5)

const forYouMovies = computed(() => {
  if (!recommendPreview.value.length) return []

  const heroIds = new Set(heroBatchMovies.value.map(item => item.movie_id))
  return recommendPreview.value.filter(item => !heroIds.has(item.movie_id)).slice(0, 6)
})

const greetingPrefix = computed(() => {
  const hour = currentHour.value
  if (hour >= 0 && hour < 5) return '凌晨好'
  if (hour >= 5 && hour < 11) return '早上好'
  if (hour >= 11 && hour < 14) return '中午好'
  if (hour >= 14 && hour < 18) return '下午好'
  if (hour >= 18 && hour < 23) return '晚上好'
  return '深夜好'
})

const greetingTitle = computed(() => {
  const name = userInfo.value.nickname || userInfo.value.username || '朋友'
  return `${greetingPrefix.value}，${name}`
})

const formatGenres = genres => {
  if (!genres) return '暂无类型信息'
  return genres.split('|').join(' · ')
}

const goToMovie = movieId => {
  router.push(`/movie/${movieId}`)
}

const pickRandomBatch = source => {
  if (!source.length) return []

  const cloned = [...source]
  const selected = []
  while (cloned.length > 0 && selected.length < 5) {
    const index = Math.floor(Math.random() * cloned.length)
    selected.push(cloned.splice(index, 1)[0])
  }
  return selected
}

const refreshHeroBatch = () => {
  heroBatchMovies.value = pickRandomBatch(heroBatchSource.value)
}

const getHotMovies = async () => {
  const res = await request.get('/recommend/hot', {
    params: { top_n: 12 }
  })
  if (res.code === 200) {
    hotMovies.value = res.data || []
  }
}

const getNewMovies = async () => {
  const res = await request.get('/movie/list', {
    params: { page: 1, page_size: 12 }
  })
  if (res.code === 200) {
    newMovies.value = res.data.list || []
  }
}

const getRecommendPreview = async () => {
  try {
    const res = await request.get('/recommend/hybrid', {
      params: { top_n: 20 }
    })
    if (res.code === 200) {
      recommendPreview.value = res.data || []
    }
  } catch (error) {
    console.error('获取首页推荐预览失败', error)
  }
}

const getStats = async () => {
  try {
    const res = await request.get('/user/stats')
    if (res.code === 200) {
      stats.value = res.data || {}
    }
  } catch (error) {
    console.error('获取用户统计失败', error)
  }
}

const searchMovies = async (page = 1) => {
  if (!searchKeyword.value.trim()) {
    ElMessage.warning('请输入搜索关键词')
    searchResults.value = []
    searchTotal.value = 0
    searchHasSearched.value = false
    return
  }

  loading.value = true
  searchPage.value = page
  searchHasSearched.value = true

  try {
    const res = await request.get('/movie/list', {
      params: {
        keyword: searchKeyword.value.trim(),
        page,
        page_size: searchPageSize
      }
    })

    if (res.code === 200) {
      searchResults.value = res.data.list || []
      searchTotal.value = res.data.total || 0
      if (!searchResults.value.length && page === 1) {
        ElMessage.info('没有找到相关电影')
      }
    } else {
      ElMessage.error(res.msg || '搜索失败')
    }
  } catch (error) {
    console.error('搜索电影失败', error)
    ElMessage.error('搜索失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

const handleSearchButtonClick = () => {
  searchMovies(1)
}

const handleSearchPageChange = page => {
  searchMovies(page)
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

const handleClearSearch = () => {
  searchKeyword.value = ''
  searchResults.value = []
  searchTotal.value = 0
  searchPage.value = 1
  searchHasSearched.value = false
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
  loading.value = true

  Promise.all([getHotMovies(), getNewMovies(), getRecommendPreview(), getStats()])
    .catch(error => {
      console.error('加载首页数据失败', error)
      ElMessage.error('首页数据加载失败')
    })
    .finally(() => {
      refreshHeroBatch()
      loading.value = false
    })

  hourTimer = setInterval(() => {
    currentHour.value = new Date().getHours()
  }, 60 * 1000)
})

onUnmounted(() => {
  if (hourTimer) clearInterval(hourTimer)
})
</script>

<style scoped>
.page-stack {
  display: grid;
  gap: 18px;
  margin-top: 18px;
}

.hero-primary {
  display: grid;
  gap: 10px;
  width: min(100%, 640px);
}

.hero-search {
  display: grid;
  grid-template-columns: minmax(0, 7fr) minmax(120px, 3fr);
  gap: 10px;
  width: 100%;
}

.hero-search :deep(.el-input__wrapper) {
  min-height: 50px;
}

.hero-search .el-button {
  min-height: 50px;
}

:deep(.hero-copy p) {
  display: none;
}

:deep(.hero-banner) {
  grid-template-columns: minmax(0, 0.95fr) minmax(0, 1.25fr);
}

:deep(.hero-copy h2) {
  font-size: clamp(24px, 2.4vw, 32px);
  line-height: 1.2;
}

:deep(.hero-metrics) {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}

:deep(.hero-metric) {
  padding: 10px;
  border-radius: 10px;
}

:deep(.hero-metric strong) {
  font-size: 18px;
  margin-bottom: 3px;
}

:deep(.hero-metric span) {
  font-size: 11px;
}

.hero-carousel-card {
  display: grid;
  gap: 10px;
  padding: 12px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.78);
  border: 1px solid rgba(255, 255, 255, 0.84);
  min-height: 100%;
}

.hero-carousel-card__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.hero-carousel-card__head span {
  display: block;
  color: var(--color-primary);
  font-size: 17px;
  font-weight: 700;
}

.hero-reco-row {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 10px;
}

.hero-reco-tile {
  display: grid;
  grid-template-rows: 170px auto;
  gap: 8px;
  min-width: 0;
  padding: 8px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.82);
  border: 1px solid rgba(255, 255, 255, 0.9);
  cursor: pointer;
}

.hero-reco-tile img,
.hero-reco-tile__placeholder {
  width: 100%;
  height: 170px;
  border-radius: 8px;
}

.hero-reco-tile img {
  object-fit: cover;
}

.hero-reco-tile__placeholder {
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, rgba(22, 107, 117, 0.9), rgba(16, 78, 86, 0.86));
  color: #eefbfd;
  font-size: 20px;
}

.hero-reco-tile__copy {
  display: grid;
  gap: 6px;
  min-width: 0;
}

.hero-reco-tile__copy h3 {
  margin: 0;
  font-size: 13px;
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.hero-reco-tile__copy p {
  margin: 0;
  color: var(--color-text-soft);
  font-size: 11px;
  line-height: 1.45;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.hero-reco-tile__meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 6px;
}

.hero-reco-tile__meta span {
  color: var(--color-text-faint);
  font-size: 10px;
}

.hero-reco-tile__meta strong {
  color: var(--color-primary-strong);
  font-size: 11px;
}

.hero-carousel-card__empty {
  color: var(--color-text-faint);
  font-size: 13px;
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
  margin-top: 22px;
}

@media (max-width: 1200px) {
  .movie-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 1024px) {
  :deep(.hero-banner) {
    grid-template-columns: 1fr;
  }

  .hero-search {
    grid-template-columns: 1fr;
  }

  .hero-reco-row {
    display: flex;
    overflow-x: auto;
    padding-bottom: 4px;
  }

  .hero-reco-tile {
    flex: 0 0 152px;
  }
}

@media (max-width: 767px) {
  .movie-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 560px) {
  .movie-grid {
    grid-template-columns: 1fr;
  }
}
</style>
