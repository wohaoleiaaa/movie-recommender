<!-- 文件说明：前端页面组件：Home 页面，负责对应业务页面的展示与交互。 -->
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
                  placeholder="搜索电影 / 类型 / 导演 / 演员"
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
                  <span>猜你喜欢</span>
                </div>
                <el-button plain :disabled="!canRefreshHeroBatch" @click="refreshHeroBatch">换一批</el-button>
              </div>

              <div v-if="heroBatchMovies.length" class="hero-reco-row">
                <article
                  v-for="movie in heroBatchMovies"
                  :key="movie.movie_id"
                  class="hero-reco-tile"
                  @click="goToMovie(movie.movie_id)"
                >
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
            :description="`没有找到与“${searchKeyword}”相关的电影，请尝试搜索电影名、类型、导演或演员。`"
            action-text="清空并返回"
            @action="handleClearSearch"
          />

          <div v-if="searchTotal > searchPageSize" class="pagination-wrap">
            <el-pagination
              v-model:current-page="searchPage"
              :page-size="searchPageSize"
              :total="searchTotal"
              layout="prev, pager, next, jumper"
              @current-change="handleSearchPageChange"
            />
          </div>
        </section>

        <template v-else>
          <section class="page-section content-tabbar surface-panel">
            <button
              v-for="item in contentTabs"
              :key="item.key"
              type="button"
              class="content-tabbar__item"
              :class="{ 'content-tabbar__item--active': activeContentTab === item.key }"
              @click="activeContentTab = item.key"
            >
              {{ item.label }}
            </button>
          </section>

          <section class="page-section surface-panel section-shell unified-content-panel">
            <SectionHeader :title="currentContentMeta.title">
              <template #action>
                <div class="content-actions">
                  <el-button plain @click="handleContentRefresh">换一批</el-button>
                  <el-button type="primary" @click="handleContentDetail">详细推荐</el-button>
                </div>
              </template>
            </SectionHeader>

            <transition name="content-fade" mode="out-in">
              <div :key="`${activeContentTab}-${contentShowFull ? 'full' : 'batch'}`">
                <div v-if="currentContentMovies.length" class="movie-grid">
                  <MovieCard
                    v-for="movie in currentContentMovies"
                    :key="movie.movie_id"
                    :movie="movie"
                    :badge="currentContentMeta.badge"
                    @select="goToMovie(movie.movie_id)"
                  />
                </div>
                <EmptyState
                  v-else
                  mark="..."
                  :title="currentContentMeta.emptyTitle"
                  :description="currentContentMeta.emptyDescription"
                  action-text="去推荐页看看"
                  @action="router.push('/recommend')"
                />
              </div>
            </transition>
          </section>
        </template>
      </div>
    </PageContainer>

    <el-dialog
      v-model="onboardingDialogVisible"
      class="preference-onboarding-dialog"
      width="760px"
      :show-close="false"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
      destroy-on-close
    >
      <div class="onboarding-header">
        <span>选择你的观影偏好</span>
        <p>帮助我们更快为你推荐感兴趣的电影</p>
      </div>

      <PreferenceEditor
        v-model="preferenceState"
        :genre-options="genreOptions"
        :era-rule="preferenceState.era_rule"
        :disabled="preferenceSubmitting"
      />

      <template #footer>
        <div class="onboarding-actions">
          <el-button :disabled="preferenceSubmitting" @click="handleSkipOnboarding">跳过</el-button>
          <el-button type="primary" :loading="preferenceSubmitting" @click="handleSaveOnboarding">
            保存并继续
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script>
export default {
  name: 'HomeView'
}
</script>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AppHeader from '../components/layout/AppHeader.vue'
import HeroBanner from '../components/layout/HeroBanner.vue'
import PageContainer from '../components/layout/PageContainer.vue'
import EmptyState from '../components/common/EmptyState.vue'
import SectionHeader from '../components/common/SectionHeader.vue'
import MovieCard from '../components/movie/MovieCard.vue'
import PreferenceEditor from '../components/preference/PreferenceEditor.vue'
import request from '../utils/request'
import { loadUserInfo } from '../utils/auth'
import { DEFAULT_PREFERENCE, getUserPreference, saveUserPreference } from '../utils/preference'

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
const randomMovies = ref([])
const recommendPreview = ref([])
const heroBatchMovies = ref([])
const activeContentTab = ref('forYou')
const contentBatchMovies = ref([])
const contentShowFull = ref(false)
const stats = ref({})
const genreOptions = ref([])
const preferenceState = ref({ ...DEFAULT_PREFERENCE })
const onboardingDialogVisible = ref(false)
const preferenceSubmitting = ref(false)
const currentHour = ref(new Date().getHours())
let hourTimer = null

const HERO_BATCH_SIZE = 5
const CONTENT_BATCH_SIZE = 12
const HOT_POOL_SIZE = 300
const LATEST_POOL_SIZE = 60
const RANDOM_POOL_SIZE = 60
const FOR_YOU_POOL_SIZE = 60

const userSignalCount = computed(
  () => (stats.value.rating_count || 0) + (stats.value.favorite_count || 0) + (stats.value.history_count || 0)
)

const heroMetrics = computed(() => [
  { value: recommendPreview.value.length || 0, label: '个性推荐候选' },
  { value: hotMovies.value.length || 0, label: '热门电影' },
  { value: userSignalCount.value || 0, label: '偏好信号' }
])

const heroBatchSource = computed(() => {
  if (recommendPreview.value.length >= HERO_BATCH_SIZE) return recommendPreview.value
  return hotMovies.value
})

const canRefreshHeroBatch = computed(() => heroBatchSource.value.length > HERO_BATCH_SIZE)

const forYouMovies = computed(() => {
  if (!recommendPreview.value.length) return []

  const heroIds = new Set(heroBatchMovies.value.map(item => item.movie_id))
  return recommendPreview.value.filter(item => !heroIds.has(item.movie_id))
})

const contentTabs = [
  { key: 'forYou', label: '为你推荐' },
  { key: 'hot', label: '热门电影' },
  { key: 'latest', label: '最新电影' },
  { key: 'random', label: '随机电影' }
]

const contentMetaMap = {
  forYou: {
    title: '最近适合你看的电影',
    badge: '为你推荐',
    emptyTitle: '暂时没有可展示的推荐内容',
    emptyDescription: '可以先去浏览或评分几部电影，系统会更快生成你的片单。'
  },
  hot: {
    title: '大家都在看',
    badge: '热门',
    emptyTitle: '热门电影暂时不可用',
    emptyDescription: '稍后刷新再试，或者先到推荐页看看。'
  },
  latest: {
    title: '最近新加入的电影',
    badge: '新入库',
    emptyTitle: '暂时没有最新入库数据',
    emptyDescription: '可以先浏览热门或个性化推荐内容。'
  },
  random: {
    title: '随便看看',
    badge: '随机',
    emptyTitle: '暂时没有随机电影',
    emptyDescription: '稍后刷新再试，或者先浏览其他片单。'
  }
}

const currentContentMeta = computed(() => contentMetaMap[activeContentTab.value] || contentMetaMap.forYou)

const currentContentSource = computed(() => {
  switch (activeContentTab.value) {
    case 'hot':
      return hotMovies.value
    case 'latest':
      return newMovies.value
    case 'random':
      return randomMovies.value
    default:
      return forYouMovies.value
  }
})

const currentContentMovies = computed(() => {
  if (contentShowFull.value) return currentContentSource.value
  return contentBatchMovies.value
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

// 函数说明：处理「pickRandomBatch」相关逻辑。
const pickRandomBatch = (source, size = HERO_BATCH_SIZE) => {
  if (!source.length) return []

  const cloned = [...source]
  const selected = []
  while (cloned.length > 0 && selected.length < size) {
    const index = Math.floor(Math.random() * cloned.length)
    selected.push(cloned.splice(index, 1)[0])
  }
  return selected
}

// 函数说明：处理「isSameBatch」相关逻辑。
const isSameBatch = (nextBatch, prevBatch) => {
  if (!nextBatch.length || !prevBatch.length || nextBatch.length !== prevBatch.length) return false
  const nextIds = nextBatch.map(item => item.movie_id).sort((a, b) => a - b)
  const prevIds = prevBatch.map(item => item.movie_id).sort((a, b) => a - b)
  return nextIds.every((id, index) => id === prevIds[index])
}

// 函数说明：处理「pickDifferentBatch」相关逻辑。
const pickDifferentBatch = (source, size, prevBatch) => {
  if (!prevBatch.length) return pickRandomBatch(source, size)

  let batch = pickRandomBatch(source, size)
  let tries = 0
  while (tries < 5 && isSameBatch(batch, prevBatch)) {
    batch = pickRandomBatch(source, size)
    tries += 1
  }
  return batch
}

// 函数说明：处理「refreshHeroBatch」相关逻辑。
const refreshHeroBatch = () => {
  heroBatchMovies.value = pickRandomBatch(heroBatchSource.value)
}

// 函数说明：处理「refreshContentBatch」相关逻辑。
const refreshContentBatch = () => {
  const source = currentContentSource.value
  contentShowFull.value = false
  if (!source.length) {
    contentBatchMovies.value = []
    return
  }

  if (source.length <= CONTENT_BATCH_SIZE) {
    contentBatchMovies.value = [...source]
    return
  }

  contentBatchMovies.value = pickDifferentBatch(source, CONTENT_BATCH_SIZE, contentBatchMovies.value)
}

// 函数说明：处理「handleContentRefresh」相关逻辑。
const handleContentRefresh = async () => {
  if (activeContentTab.value === 'hot' && hotMovies.value.length <= CONTENT_BATCH_SIZE) {
    await getHotMovies()
  }
  if (activeContentTab.value === 'latest' && newMovies.value.length <= CONTENT_BATCH_SIZE) {
    await getNewMovies()
  }
  if (activeContentTab.value === 'random') {
    await getRandomMovies()
  }
  if (activeContentTab.value === 'forYou' && forYouMovies.value.length <= CONTENT_BATCH_SIZE) {
    await getRecommendPreview()
  }
  refreshContentBatch()
}

// 函数说明：处理「handleContentDetail」相关逻辑。
const handleContentDetail = () => {
  router.push('/recommend')
}

// 函数说明：处理「getHotMovies」相关逻辑。
const getHotMovies = async () => {
  const res = await request.get('/recommend/hot', {
    params: { top_n: HOT_POOL_SIZE }
  })
  if (res.code === 200) {
    hotMovies.value = res.data || []
  }
}

// 函数说明：处理「getNewMovies」相关逻辑。
const getNewMovies = async () => {
  const currentYear = new Date().getFullYear()
  const res = await request.get('/movie/list', {
    params: {
      page: 1,
      page_size: LATEST_POOL_SIZE,
      sort: 'random',
      year_start: currentYear - 9,
      year_end: currentYear
    }
  })
  if (res.code === 200) {
    newMovies.value = res.data.list || []
  }
}

// 函数说明：处理「getRandomMovies」相关逻辑。
const getRandomMovies = async () => {
  const res = await request.get('/movie/list', {
    params: { page: 1, page_size: RANDOM_POOL_SIZE, sort: 'random' }
  })
  if (res.code === 200) {
    randomMovies.value = res.data.list || []
  }
}

// 函数说明：处理「getRecommendPreview」相关逻辑。
const getRecommendPreview = async () => {
  try {
    const res = await request.get('/recommend/hybrid', {
      params: { top_n: FOR_YOU_POOL_SIZE }
    })
    if (res.code === 200) {
      recommendPreview.value = res.data || []
    }
  } catch (error) {
    console.error('获取首页推荐预览失败', error)
  }
}

// 函数说明：处理「getStats」相关逻辑。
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

// 函数说明：处理「getGenreOptions」相关逻辑。
const getGenreOptions = async () => {
  try {
    const res = await request.get('/movie/genres')
    if (res.code === 200) {
      genreOptions.value = res.data || []
    }
  } catch (error) {
    console.error('获取电影类型失败', error)
  }
}

// 函数说明：处理「loadPreferenceState」相关逻辑。
const loadPreferenceState = async () => {
  try {
    const preference = await getUserPreference()
    preferenceState.value = preference
    onboardingDialogVisible.value = preference.needs_onboarding
  } catch (error) {
    console.error('获取用户偏好失败', error)
    preferenceState.value = { ...DEFAULT_PREFERENCE }
    onboardingDialogVisible.value = false
  }
}

// 函数说明：处理「refreshPreviewAfterPreferenceSaved」相关逻辑。
const refreshPreviewAfterPreferenceSaved = async () => {
  await getRecommendPreview()
  refreshHeroBatch()
  if (activeContentTab.value === 'forYou') {
    refreshContentBatch()
  }
}

// 函数说明：处理「persistPreference」相关逻辑。
const persistPreference = async (payload, successMessage) => {
  preferenceSubmitting.value = true
  try {
    const savedPreference = await saveUserPreference(payload)
    preferenceState.value = savedPreference
    onboardingDialogVisible.value = false
    ElMessage.success(successMessage)
    await refreshPreviewAfterPreferenceSaved()
  } catch (error) {
    console.error('保存用户偏好失败', error)
    ElMessage.error(error.message || '保存偏好失败')
  } finally {
    preferenceSubmitting.value = false
  }
}

// 函数说明：处理「handleSaveOnboarding」相关逻辑。
const handleSaveOnboarding = async () => {
  await persistPreference(
    {
      ...preferenceState.value,
      onboarding_completed: 1
    },
    '观影偏好已保存'
  )
}

// 函数说明：处理「handleSkipOnboarding」相关逻辑。
const handleSkipOnboarding = async () => {
  await persistPreference(
    {
      ...preferenceState.value,
      onboarding_completed: 1
    },
    '已跳过首次偏好引导'
  )
}

// 函数说明：处理「searchMovies」相关逻辑。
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
        ElMessage.info('没有找到相关电影，请尝试电影名、类型、导演或演员')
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

// 函数说明：处理「handleSearchButtonClick」相关逻辑。
const handleSearchButtonClick = () => {
  searchMovies(1)
}

const handleSearchPageChange = page => {
  searchMovies(page)
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

// 函数说明：处理「handleClearSearch」相关逻辑。
const handleClearSearch = () => {
  searchKeyword.value = ''
  searchResults.value = []
  searchTotal.value = 0
  searchPage.value = 1
  searchHasSearched.value = false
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
  const user = await loadUserInfo()
  if (!user) {
    ElMessage.error('请先登录')
    router.push('/login')
    return
  }

  userInfo.value = user
  loading.value = true

  Promise.all([
    getHotMovies(),
    getNewMovies(),
    getRandomMovies(),
    getRecommendPreview(),
    getStats(),
    getGenreOptions(),
    loadPreferenceState()
  ])
    .catch(error => {
      console.error('加载首页数据失败', error)
      ElMessage.error('首页数据加载失败')
    })
    .finally(() => {
      refreshHeroBatch()
      refreshContentBatch()
      loading.value = false
    })

  hourTimer = setInterval(() => {
    currentHour.value = new Date().getHours()
  }, 60 * 1000)
})

onUnmounted(() => {
  if (hourTimer) clearInterval(hourTimer)
})

watch(activeContentTab, async tab => {
  if (tab === 'random' && !randomMovies.value.length) {
    await getRandomMovies()
  }
  refreshContentBatch()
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
  width: min(100%, 580px);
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
  grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr);
}

:deep(.hero-copy) {
  max-width: none;
}

:deep(.hero-copy h2) {
  max-width: 18ch;
  font-size: clamp(24px, 2.4vw, 34px);
  line-height: 1.2;
  white-space: normal;
  overflow: visible;
  text-overflow: clip;
  word-break: keep-all;
  overflow-wrap: break-word;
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

.content-tabbar {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
  padding: 8px;
  position: sticky;
  top: 8px;
  z-index: 3;
}

.content-tabbar__item {
  border: 0;
  min-height: 42px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.7);
  color: rgba(22, 107, 117, 0.78);
  font-weight: 800;
  cursor: pointer;
  transition: background 0.2s ease, color 0.2s ease, transform 0.2s ease;
}

.content-tabbar__item:hover {
  transform: translateY(-1px);
  color: var(--color-text);
}

.content-tabbar__item--active {
  background: linear-gradient(135deg, rgba(22, 107, 117, 0.16), rgba(255, 255, 255, 0.9));
  color: var(--color-primary-strong);
  font-weight: 800;
}

.unified-content-panel {
  min-height: 520px;
}

.unified-content-panel :deep(.section-header) {
  margin-bottom: 14px;
}

.unified-content-panel :deep(.copy) {
  gap: 0;
}

.unified-content-panel :deep(.copy h3) {
  font-weight: 700;
}

.content-actions {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.content-fade-enter-active,
.content-fade-leave-active {
  transition: opacity 0.18s ease;
}

.content-fade-enter-from,
.content-fade-leave-to {
  opacity: 0.2;
}

.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 22px;
}

.onboarding-header {
  display: grid;
  gap: 6px;
  margin-bottom: 18px;
}

.onboarding-header span {
  color: var(--color-primary-strong);
  font-size: 24px;
  font-weight: 800;
}

.onboarding-header p {
  margin: 0;
  color: var(--color-text-soft);
  font-size: 14px;
  line-height: 1.8;
}

.onboarding-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

:deep(.preference-onboarding-dialog) {
  border-radius: 22px;
  overflow: hidden;
}

:deep(.preference-onboarding-dialog .el-dialog__body) {
  padding-top: 10px;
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

  .content-tabbar {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    position: static;
  }

  .content-actions {
    width: 100%;
  }

  .content-actions .el-button {
    flex: 1;
  }
}

@media (max-width: 560px) {
  .movie-grid {
    grid-template-columns: 1fr;
  }

  .onboarding-actions {
    width: 100%;
  }

  .onboarding-actions .el-button {
    flex: 1;
  }
}
</style>
