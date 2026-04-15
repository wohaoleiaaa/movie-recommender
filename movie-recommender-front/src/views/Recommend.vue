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

        <section class="surface-panel section-shell">
          <SectionHeader
            eyebrow="推荐方式"
            title="切换推荐视角"
            subtitle="默认使用混合推荐。你也可以切换为内容相似、相似用户或潜在因子，查看不同推荐结果。"
          />

          <div class="strategy-toolbar">
            <div class="strategy-pills" role="tablist" aria-label="recommend strategy">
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

            <aside class="strategy-note">
              <span>当前策略</span>
              <strong>{{ currentStrategy.strategyLabel }}</strong>
              <p>{{ currentStrategy.strategyHint }}</p>
            </aside>
          </div>
        </section>

        <section class="surface-panel section-shell">
          <SectionHeader
            eyebrow="推荐结果"
            :title="currentStrategy.feedTitle"
            :subtitle="currentStrategy.feedSubtitle"
          >
            <template #action>
              <el-button type="primary" :loading="loading" @click="refreshRecommend">换一组片单</el-button>
            </template>
          </SectionHeader>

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
            mark="R"
            title="当前还没有可展示的推荐结果"
            description="先在首页浏览、评分或收藏几部电影，系统会更快建立你的偏好画像。"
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
const activeTab = ref('hybrid')
const recommendMovies = ref([])
const stats = ref({})

const strategyOptions = [
  {
    key: 'hybrid',
    label: '混合推荐',
    tagline: '默认主推荐，兼顾稳定与探索'
  },
  {
    key: 'content',
    label: '内容相似',
    tagline: '优先按题材和内容特征匹配'
  },
  {
    key: 'collaborative',
    label: '相似用户',
    tagline: '参考同口味用户的高分电影'
  },
  {
    key: 'svd',
    label: '潜在因子',
    tagline: '预测你可能会给高分的电影'
  }
]

const strategyContent = {
  hybrid: {
    badge: '主推荐',
    strategyLabel: '混合推荐',
    strategyHint: '融合多个模型信号，适合日常使用。',
    feedTitle: '今日为你推荐',
    feedSubtitle: '结合题材偏好、相似用户和预测分数，优先展示当前最值得先看的电影。'
  },
  content: {
    badge: '内容相似',
    strategyLabel: '内容相似',
    strategyHint: '更关注题材和内容邻近关系。',
    feedTitle: '按内容相似度推荐',
    feedSubtitle: '如果你想围绕已知兴趣继续扩展片单，这个视角会更直接。'
  },
  collaborative: {
    badge: '相似用户',
    strategyLabel: '相似用户',
    strategyHint: '通过同口味用户行为补充探索。',
    feedTitle: '按相似用户推荐',
    feedSubtitle: '更容易发现“题材不同但口碑命中”的电影。'
  },
  svd: {
    badge: '预测分',
    strategyLabel: '潜在因子',
    strategyHint: '偏向模型预测和潜在兴趣发现。',
    feedTitle: '按预测分数推荐',
    feedSubtitle: '适合探索你可能会喜欢但还没接触过的电影。'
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
    const params = { top_n: 30 }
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
        ElMessage.info('当前策略暂时没有返回结果')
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
      return `因为你最近在看 ${firstGenre} 相关电影`
    case 'collaborative':
      return '同口味用户普遍给出更高评分'
    case 'svd':
      return movie.predict_score != null
        ? `模型预测分 ${Number(movie.predict_score).toFixed(1)}`
        : '模型认为这部电影与你的偏好接近'
    case 'hybrid':
      return '综合题材偏好、同口味用户和模型分数'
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
  gap: 20px;
  margin-top: 18px;
}

.strategy-toolbar {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  gap: 14px;
}

.strategy-pills {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}

.strategy-pill {
  display: grid;
  gap: 6px;
  padding: 14px;
  border: 1px solid rgba(16, 47, 54, 0.1);
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.72);
  text-align: left;
  cursor: pointer;
  transition: transform 0.2s ease, border-color 0.2s ease, background 0.2s ease;
}

.strategy-pill:hover {
  transform: translateY(-1px);
}

.strategy-pill strong {
  font-size: 15px;
}

.strategy-pill span {
  color: var(--color-text-soft);
  line-height: 1.5;
  font-size: 12px;
}

.strategy-pill--active {
  border-color: rgba(22, 107, 117, 0.3);
  background: linear-gradient(135deg, rgba(22, 107, 117, 0.12), rgba(255, 255, 255, 0.84));
}

.strategy-note {
  display: grid;
  align-content: start;
  gap: 6px;
  padding: 14px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.78);
  border: 1px solid rgba(255, 255, 255, 0.84);
}

.strategy-note span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.strategy-note strong {
  font-size: 18px;
}

.strategy-note p {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.55;
  font-size: 13px;
}

.movie-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 18px;
}

@media (max-width: 1200px) {
  .strategy-toolbar {
    grid-template-columns: 1fr;
  }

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
