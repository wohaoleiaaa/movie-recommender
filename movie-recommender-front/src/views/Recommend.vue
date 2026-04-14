<template>
  <div class="recommend-page">
    <PageContainer>
      <AppHeader
        :user="userInfo"
        active-path="/recommend"
        title="Movie Recommender"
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

        <section class="surface-panel section-shell">
          <SectionHeader
            eyebrow="Algorithm Switch"
            title="切换推荐策略"
            subtitle="四条推荐通道共用同一套界面，但会解释当前结果的来源，便于展示推荐系统的内部逻辑。"
          >
            <template #action>
              <el-button type="primary" :loading="loading" @click="refreshRecommend">换一批结果</el-button>
            </template>
          </SectionHeader>

          <div class="strategy-pills">
            <button
              v-for="item in strategyOptions"
              :key="item.key"
              type="button"
              class="strategy-pill"
              :class="{ 'strategy-pill--active': activeTab === item.key }"
              @click="handleTabChange(item.key)"
            >
              <strong>{{ item.label }}</strong>
              <span>{{ item.tagline }}</span>
            </button>
          </div>
        </section>

        <section class="surface-panel section-shell">
          <SectionHeader
            eyebrow="Recommendation Feed"
            :title="currentStrategy.feedTitle"
            :subtitle="currentStrategy.feedSubtitle"
          />

          <div v-if="recommendMovies.length > 0" class="movie-grid">
            <MovieCard
              v-for="movie in recommendMovies"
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
            mark="AI"
            title="当前还没有可展示的推荐结果"
            description="这通常意味着你的评分或交互样本还不够。先去首页浏览电影并留下评分，推荐页会明显变得更像你的个人片单。"
            action-text="去首页补充行为"
            @action="goToHome"
          />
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

const userInfo = ref({})
const loading = ref(true)
const activeTab = ref('content')
const recommendMovies = ref([])
const stats = ref({})

const strategyOptions = [
  {
    key: 'content',
    label: '内容推荐',
    tagline: '基于题材、相似类型与内容特征'
  },
  {
    key: 'collaborative',
    label: '协同过滤',
    tagline: '参考相似用户对电影的高分行为'
  },
  {
    key: 'svd',
    label: 'SVD',
    tagline: '通过潜在因子模型预测你会喜欢什么'
  },
  {
    key: 'hybrid',
    label: '混合推荐',
    tagline: '融合多路算法，作为系统主输出'
  }
]

const strategyContent = {
  content: {
    badge: '内容画像',
    feedTitle: '基于内容的推荐结果',
    feedSubtitle: '适合冷启动，也最容易解释。系统会优先给出与你已经喜欢题材相近的电影。'
  },
  collaborative: {
    badge: '相似用户',
    feedTitle: '协同过滤推荐结果',
    feedSubtitle: '当用户样本变多，系统会把与你口味接近的人喜欢的电影带到你的片单里。'
  },
  svd: {
    badge: '预测分数',
    feedTitle: 'SVD 潜在因子推荐结果',
    feedSubtitle: '这部分结果更强调模型预测能力，适合展示系统对潜在兴趣的挖掘。'
  },
  hybrid: {
    badge: '融合排序',
    feedTitle: '混合推荐结果',
    feedSubtitle: '融合内容、协同过滤和潜在因子排序，是当前系统的综合推荐视图。'
  }
}

const currentStrategy = computed(() => strategyContent[activeTab.value] || strategyContent.hybrid)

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

const getRecommendations = async () => {
  loading.value = true
  try {
    const params = { top_n: 24 }
    let res

    switch (activeTab.value) {
      case 'content':
        res = await request.get('/recommend/content', { params })
        break
      case 'collaborative':
        res = await request.get('/recommend/collaborative', { params })
        break
      case 'svd':
        res = await request.get('/recommend/svd', { params })
        break
      default:
        res = await request.get('/recommend/hybrid', { params })
        break
    }

    if (res.code === 200) {
      const allMovies = res.data || []
      if (allMovies.length > 12) {
        const shuffled = [...allMovies].sort(() => Math.random() - 0.5)
        recommendMovies.value = shuffled.slice(0, 12)
      } else {
        recommendMovies.value = allMovies
      }

      if (!recommendMovies.value.length) {
        ElMessage.info('当前推荐策略暂时没有返回结果')
      }
    } else {
      ElMessage.warning(res.msg || '获取推荐失败')
    }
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
      return `因为你偏好 ${firstGenre} 类型`
    case 'collaborative':
      return '相似口味用户给出了更高评价'
    case 'svd':
      return movie.predict_score != null
        ? `模型预测你会给出 ${Number(movie.predict_score).toFixed(1)} 分`
        : '潜在因子模型认为它适合你'
    case 'hybrid':
      return '综合题材偏好、相似用户和预测分数后得到'
    default:
      return '系统推荐'
  }
}

const handleTabChange = key => {
  if (key === activeTab.value) return
  activeTab.value = key
  getRecommendations()
}

const refreshRecommend = () => {
  getRecommendations()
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
  gap: 24px;
  margin-top: 24px;
}

.strategy-pills {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
}

.strategy-pill {
  display: grid;
  gap: 8px;
  padding: 18px;
  border: 1px solid rgba(18, 52, 59, 0.08);
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.64);
  text-align: left;
  cursor: pointer;
  transition: transform 0.22s ease, border-color 0.22s ease, background 0.22s ease;
}

.strategy-pill:hover {
  transform: translateY(-2px);
}

.strategy-pill strong {
  font-size: 16px;
}

.strategy-pill span {
  color: var(--color-text-soft);
  line-height: 1.6;
}

.strategy-pill--active {
  border-color: rgba(201, 109, 59, 0.28);
  background: linear-gradient(135deg, rgba(255, 248, 238, 0.95), rgba(255, 255, 255, 0.82));
  box-shadow: 0 20px 30px rgba(169, 72, 29, 0.08);
}

.movie-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 22px;
}

@media (max-width: 1200px) {
  .strategy-pills,
  .movie-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .strategy-pills,
  .movie-grid {
    grid-template-columns: 1fr;
  }
}
</style>
