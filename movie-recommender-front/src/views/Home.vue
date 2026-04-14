<template>
  <div class="home-page">
    <PageContainer>
      <AppHeader
        :user="userInfo"
        active-path="/home"
        title="Movie Recommender"
        subtitle="电影推荐系统"
        @logout="handleLogout"
      />

      <div class="page-stack" v-loading="loading">
        <HeroBanner
          eyebrow="Hybrid Recommendation Product"
          title="把搜索、内容发现和个性推荐放进同一个首页"
          description="首页不再只是电影列表。它先给出推荐系统的产品定位，再把搜索入口、热门内容和新片流统一成一条更清晰的用户路径。"
          :metrics="heroMetrics"
        >
          <template #actions>
            <div class="hero-search">
              <el-input
                v-model="searchKeyword"
                placeholder="搜索电影名称、类型或你想重看的片子"
                @keyup.enter="handleSearchButtonClick"
                @clear="handleClearSearch"
                clearable
              />
              <el-button type="primary" @click="handleSearchButtonClick">立即搜索</el-button>
              <el-button plain @click="router.push('/recommend')">查看推荐页</el-button>
            </div>
          </template>

          <template #aside>
            <div class="hero-gallery">
              <div class="hero-gallery__card hero-gallery__card--primary">
                <span>当前会话</span>
                <strong>{{ userInfo.nickname || userInfo.username || '用户' }}</strong>
                <p>系统会把你的浏览、评分和收藏动作同步回推荐通道。</p>
              </div>
              <div class="hero-gallery__stack">
                <article
                  v-for="movie in heroPosterMovies"
                  :key="movie.movie_id"
                  class="hero-poster"
                  @click="goToMovie(movie.movie_id)"
                >
                  <img v-if="movie.poster_url" :src="movie.poster_url" :alt="movie.title" />
                  <div v-else class="hero-poster__placeholder">{{ movie.title?.slice(0, 2) }}</div>
                  <div class="hero-poster__copy">
                    <strong>{{ movie.title }}</strong>
                    <span>{{ formatGenres(movie.genres) }}</span>
                  </div>
                </article>
              </div>
            </div>
          </template>
        </HeroBanner>

        <section v-if="searchHasSearched" class="page-section surface-panel section-shell">
          <SectionHeader
            eyebrow="Search Result"
            :title="`找到 ${searchTotal} 部相关电影`"
            subtitle="搜索结果优先作为内容入口，便于你从明确兴趣转入详情页与评分流程。"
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
            :description="`没有找到与“${searchKeyword}”相关的电影，可以换一个关键词，或直接去热门片单中继续浏览。`"
            action-text="回到首页推荐"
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
          <section class="page-section feature-grid">
            <article v-for="feature in featureCards" :key="feature.title" class="feature-card surface-panel">
              <span>{{ feature.label }}</span>
              <h3>{{ feature.title }}</h3>
              <p>{{ feature.description }}</p>
            </article>
          </section>

          <section class="page-section surface-panel section-shell">
            <SectionHeader
              eyebrow="Popular Right Now"
              title="热门电影"
              subtitle="这里保留最容易吸引用户点击的高热度内容，用来承接首次进入系统的探索行为。"
            >
              <template #action>
                <el-button plain @click="router.push('/recommend')">去看个性推荐</el-button>
              </template>
            </SectionHeader>

            <div class="movie-grid">
              <MovieCard
                v-for="movie in hotMovies"
                :key="movie.movie_id"
                :movie="movie"
                badge="热度片单"
                @select="goToMovie(movie.movie_id)"
              />
            </div>
          </section>

          <section class="page-section surface-panel section-shell">
            <SectionHeader
              eyebrow="Fresh Library"
              title="最新入库"
              subtitle="用最新电影流强化系统的内容感，让首页既像推荐产品，也像真实的电影内容平台。"
            />

            <div class="movie-grid">
              <MovieCard
                v-for="movie in newMovies"
                :key="movie.movie_id"
                :movie="movie"
                badge="新片更新"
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
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AppHeader from '../components/layout/AppHeader.vue'
import HeroBanner from '../components/layout/HeroBanner.vue'
import PageContainer from '../components/layout/PageContainer.vue'
import EmptyState from '../components/common/EmptyState.vue'
import SectionHeader from '../components/common/SectionHeader.vue'
import MovieCard from '../components/movie/MovieCard.vue'
import request from '../utils/request'

const router = useRouter()

const userInfo = ref({})
const loading = ref(true)
const searchKeyword = ref('')
const searchResults = ref([])
const searchTotal = ref(0)
const searchPage = ref(1)
const searchPageSize = 24
const searchHasSearched = ref(false)
const hotMovies = ref([])
const newMovies = ref([])

const heroMetrics = computed(() => [
  { value: '4', label: '推荐通道' },
  { value: hotMovies.value.length || 0, label: '热门电影' },
  { value: newMovies.value.length || 0, label: '最新入库' }
])

const heroPosterMovies = computed(() => hotMovies.value.slice(0, 3))

const featureCards = [
  {
    label: 'Recommend',
    title: '把混合推荐作为产品主线，而不是藏在后台接口里',
    description: '首页先解释系统价值，再把用户导向推荐页和电影详情，逻辑更完整。'
  },
  {
    label: 'Search',
    title: '搜索变成视觉中心，用来承接明确兴趣',
    description: '用户可以从明确片名搜索开始，再通过评分和收藏反向喂给推荐系统。'
  },
  {
    label: 'Content',
    title: '热门与新片区块保留内容平台的“逛”感',
    description: '答辩展示时，首页既能说明系统定位，也能展示真实的电影内容流。'
  }
]

const formatGenres = genres => {
  if (!genres) return '暂无类型信息'
  return genres.split('|').join(' · ')
}

const goToMovie = movieId => {
  router.push(`/movie/${movieId}`)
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

onMounted(() => {
  const user = localStorage.getItem('userInfo')
  if (!user) {
    ElMessage.error('请先登录')
    router.push('/login')
    return
  }

  userInfo.value = JSON.parse(user)
  loading.value = true

  Promise.all([getHotMovies(), getNewMovies()])
    .catch(error => {
      console.error('加载首页数据失败', error)
      ElMessage.error('首页数据加载失败')
    })
    .finally(() => {
      loading.value = false
    })
})
</script>

<style scoped>
.page-stack {
  display: grid;
  gap: 24px;
  margin-top: 24px;
}

.hero-search {
  display: grid;
  grid-template-columns: minmax(320px, 1fr) auto auto;
  gap: 12px;
  width: min(100%, 760px);
}

.hero-gallery {
  display: grid;
  gap: 16px;
  height: 100%;
}

.hero-gallery__card {
  padding: 24px;
  border-radius: 24px;
  color: #fffaf3;
}

.hero-gallery__card--primary {
  background:
    linear-gradient(135deg, rgba(20, 107, 115, 0.95), rgba(11, 75, 82, 0.92)),
    linear-gradient(135deg, rgba(242, 184, 75, 0.1), transparent);
  box-shadow: var(--shadow-card);
}

.hero-gallery__card span {
  display: block;
  margin-bottom: 12px;
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  opacity: 0.76;
}

.hero-gallery__card strong {
  display: block;
  margin-bottom: 10px;
  font-family: var(--font-display);
  font-size: 30px;
}

.hero-gallery__card p {
  margin: 0;
  line-height: 1.7;
  opacity: 0.88;
}

.hero-gallery__stack {
  display: grid;
  gap: 14px;
}

.hero-poster {
  display: grid;
  grid-template-columns: 80px minmax(0, 1fr);
  gap: 14px;
  padding: 12px;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.72);
  cursor: pointer;
}

.hero-poster img,
.hero-poster__placeholder {
  width: 80px;
  height: 110px;
  border-radius: 16px;
}

.hero-poster img {
  object-fit: cover;
}

.hero-poster__placeholder {
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, rgba(201, 109, 59, 0.84), rgba(20, 107, 115, 0.82));
  color: rgba(255, 255, 255, 0.86);
  font-family: var(--font-display);
  font-size: 28px;
}

.hero-poster__copy {
  display: grid;
  align-content: center;
  gap: 8px;
}

.hero-poster__copy strong {
  font-size: 16px;
}

.hero-poster__copy span {
  color: var(--color-text-soft);
  line-height: 1.5;
}

.feature-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}

.feature-card {
  display: grid;
  gap: 14px;
  padding: 24px;
}

.feature-card span {
  color: var(--color-secondary);
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.feature-card h3 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 24px;
  line-height: 1.15;
}

.feature-card p {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.7;
}

.movie-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 22px;
}

.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 28px;
}

@media (max-width: 1200px) {
  .movie-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 1024px) {
  .feature-grid {
    grid-template-columns: 1fr;
  }

  .hero-search {
    grid-template-columns: 1fr;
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
