<template>
  <div class="recommend-page">
    <PageContainer>
      <AppHeader
        :user="userInfo"
        active-path="/recommend"
        title="电影推荐"
        subtitle="推荐"
        @logout="handleLogout"
      />

      <div class="page-stack" v-loading="loading">
        <RecommendationOverview
          :active-key="activeTab"
          :rated-count="stats.rating_count || 0"
          :favorite-count="stats.favorite_count || 0"
          :history-count="stats.history_count || 0"
        />

        <section class="page-section content-tabbar surface-panel">
          <button
            v-for="item in strategyOptions"
            :key="item.key"
            type="button"
            class="content-tabbar__item"
            :class="{ 'content-tabbar__item--active': activeTab === item.key }"
            @click="handleTabChange(item.key)"
          >
            {{ item.label }}
          </button>
        </section>

        <section class="page-section surface-panel section-shell unified-content-panel">
          <SectionHeader :title="currentStrategy.feedTitle">
            <template #action>
              <div class="content-actions">
                <el-button plain :loading="loading" @click="refreshRecommendBatch">换一批</el-button>
                <el-button type="primary" :loading="loading" @click="showDetailedRecommend">详细推荐</el-button>
              </div>
            </template>
          </SectionHeader>

          <transition name="content-fade" mode="out-in">
            <div :key="`${activeTab}-${recommendShowFull ? 'full' : 'batch'}`">
              <div v-if="currentRecommendList.length > 0" class="movie-grid">
                <MovieCard
                  v-for="movie in currentRecommendList"
                  :key="movie.movie_id"
                  :movie="movie"
                  variant="recommend"
                  :badge="currentStrategy.badge"
                  :reason="buildReason(movie)"
                  @select="goToMovie(movie.movie_id)"
                />
              </div>

              <EmptyState
                v-else
                mark="R"
                title="当前还没有可展示的推荐结果"
                description="先在首页浏览、评分或收藏几部电影，系统会更快给出合适推荐。"
                action-text="去首页补充行为"
                @action="goToHome"
              />
            </div>
          </transition>
        </section>
      </div>
    </PageContainer>
  </div>
</template>

<script>
export default {
  name: 'RecommendView'
}
</script>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AppHeader from '../components/layout/AppHeader.vue'
import PageContainer from '../components/layout/PageContainer.vue'
import EmptyState from '../components/common/EmptyState.vue'
import SectionHeader from '../components/common/SectionHeader.vue'
import MovieCard from '../components/movie/MovieCard.vue'
import RecommendationOverview from '../components/recommend/RecommendationOverview.vue'
import request from '../utils/request'
import { loadUserInfo } from '../utils/auth'

const router = useRouter()

const RECOMMEND_POOL_SIZE = 36
const RECOMMEND_BATCH_SIZE = 12

const userInfo = ref({})
const loading = ref(true)
const activeTab = ref('hybrid')
const recommendPool = ref([])
const recommendBatch = ref([])
const recommendShowFull = ref(false)
const stats = ref({})

const strategyOptions = [
  { key: 'hybrid', label: '混合推荐' },
  { key: 'content', label: '内容相似' },
  { key: 'collaborative', label: '相似用户' },
  { key: 'svd', label: '潜在因子' }
]

const strategyContent = {
  hybrid: {
    badge: '主推荐',
    feedTitle: '今日为你推荐'
  },
  content: {
    badge: '内容相似',
    feedTitle: '内容相似推荐'
  },
  collaborative: {
    badge: '相似用户',
    feedTitle: '相似用户推荐'
  },
  svd: {
    badge: '潜在因子',
    feedTitle: '潜在兴趣推荐'
  }
}

const currentStrategy = computed(() => strategyContent[activeTab.value] || strategyContent.hybrid)

const currentRecommendList = computed(() => {
  if (recommendShowFull.value) return recommendPool.value
  return recommendBatch.value
})

const goToMovie = movieId => {
  router.push(`/movie/${movieId}`)
}

const goToHome = () => {
  router.push('/home')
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

const pickRandomBatch = (source, size = RECOMMEND_BATCH_SIZE) => {
  if (!source.length) return []

  const cloned = [...source]
  const selected = []
  while (cloned.length > 0 && selected.length < size) {
    const index = Math.floor(Math.random() * cloned.length)
    selected.push(cloned.splice(index, 1)[0])
  }
  return selected
}

const isSameBatch = (nextBatch, prevBatch) => {
  if (!nextBatch.length || !prevBatch.length || nextBatch.length !== prevBatch.length) return false
  const nextIds = nextBatch.map(item => item.movie_id).sort((a, b) => a - b)
  const prevIds = prevBatch.map(item => item.movie_id).sort((a, b) => a - b)
  return nextIds.every((id, index) => id === prevIds[index])
}

const pickDifferentBatch = (source, prevBatch) => {
  if (!prevBatch.length) return pickRandomBatch(source, RECOMMEND_BATCH_SIZE)

  let batch = pickRandomBatch(source, RECOMMEND_BATCH_SIZE)
  let tries = 0
  while (tries < 5 && isSameBatch(batch, prevBatch)) {
    batch = pickRandomBatch(source, RECOMMEND_BATCH_SIZE)
    tries += 1
  }
  return batch
}

const updateRecommendBatch = () => {
  recommendShowFull.value = false
  if (!recommendPool.value.length) {
    recommendBatch.value = []
    return
  }

  if (recommendPool.value.length <= RECOMMEND_BATCH_SIZE) {
    recommendBatch.value = [...recommendPool.value]
    return
  }

  recommendBatch.value = pickDifferentBatch(recommendPool.value, recommendBatch.value)
}

const requestRecommendations = async () => {
  const params = { top_n: RECOMMEND_POOL_SIZE }
  switch (activeTab.value) {
    case 'content':
      return request.get('/recommend/content', { params })
    case 'collaborative':
      return request.get('/recommend/collaborative', { params })
    case 'svd':
      return request.get('/recommend/svd', { params })
    default:
      return request.get('/recommend/hybrid', { params })
  }
}

const getRecommendations = async () => {
  loading.value = true
  try {
    const res = await requestRecommendations()
    if (res.code === 200) {
      recommendPool.value = res.data || []
      updateRecommendBatch()
      if (!recommendPool.value.length) {
        ElMessage.info('当前模式暂时没有返回结果')
      }
      return
    }
    ElMessage.warning(res.msg || '获取推荐失败')
  } catch (error) {
    console.error('获取推荐失败', error)
    ElMessage.error('获取推荐失败，请检查后端服务')
  } finally {
    loading.value = false
  }
}

const buildReason = movie => {
  const firstGenre = movie.genres ? movie.genres.split('|')[0] : '当前兴趣'

  switch (activeTab.value) {
    case 'content':
      return `和你近期在看的 ${firstGenre} 更接近`
    case 'collaborative':
      return '与你口味接近的用户更常选择'
    case 'svd':
      return movie.predict_score != null
        ? `模型预测偏好分 ${Number(movie.predict_score).toFixed(1)}`
        : '模型判断你可能会喜欢'
    case 'hybrid':
      return '结合你的评分、收藏和浏览行为'
    default:
      return '系统推荐'
  }
}

const handleTabChange = key => {
  if (key === activeTab.value) return
  activeTab.value = key
  getRecommendations()
}

const refreshRecommendBatch = async () => {
  if (recommendPool.value.length > RECOMMEND_BATCH_SIZE) {
    updateRecommendBatch()
    return
  }
  await getRecommendations()
}

const showDetailedRecommend = async () => {
  if (!recommendPool.value.length) {
    await getRecommendations()
  }
  recommendShowFull.value = true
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

  Promise.all([getStats(), getRecommendations()]).catch(error => {
    console.error('初始化推荐页失败', error)
  })
})
</script>

<style scoped>
.page-stack {
  display: grid;
  gap: 16px;
  margin-top: 18px;
}

.content-tabbar {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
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

.movie-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 18px;
}

@media (max-width: 1200px) {
  .movie-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 1024px) {
  .content-tabbar {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 767px) {
  .movie-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .content-tabbar {
    grid-template-columns: 1fr;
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
}
</style>
