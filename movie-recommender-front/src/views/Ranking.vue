<!-- 文件说明：前端页面组件：Ranking 页面，负责对应业务页面的展示与交互。 -->
<template>
  <div class="ranking-page">
    <PageContainer>
      <AppHeader
        :user="userInfo"
        active-path="/ranking"
        title="电影推荐"
        subtitle="排行榜"
        @logout="handleLogout"
      />

      <div class="page-stack">
        <section class="surface-panel ranking-hero">
          <div class="hero-copy">
            <span class="hero-kicker">电影榜单</span>
            <h2>排行榜</h2>
            <p>发现当前最受欢迎、口碑最高、最值得关注的电影。</p>
          </div>
          <div class="hero-status">
            <span>数据实时更新</span>
            <strong>{{ movieTotal }}</strong>
            <small>当前榜单电影</small>
          </div>
        </section>

        <section class="surface-panel ranking-tabs">
          <button
            v-for="tab in rankingTabs"
            :key="tab.type"
            type="button"
            class="ranking-tab"
            :class="{ 'ranking-tab--active': activeType === tab.type }"
            @click="switchRanking(tab.type)"
          >
            <span>{{ tab.label }}</span>
            <small>{{ tab.short }}</small>
          </button>
        </section>

        <section class="surface-panel genre-strip">
          <span class="genre-label">类型</span>
          <button
            type="button"
            class="genre-chip"
            :class="{ 'genre-chip--active': !selectedGenre }"
            @click="switchGenre('')"
          >
            全部
          </button>
          <button
            v-for="genre in genres"
            :key="genre"
            type="button"
            class="genre-chip"
            :class="{ 'genre-chip--active': selectedGenre === genre }"
            @click="switchGenre(genre)"
          >
            {{ genre }}
          </button>
        </section>

        <div class="ranking-content" v-loading="loading">
          <template v-if="movies.length">
            <section v-if="topMovies.length" class="top-grid">
              <article
                v-for="(movie, index) in topMovies"
                :key="movie.movie_id"
                class="top-card"
                :class="{ 'top-card--first': index === 0 }"
                @click="goToMovie(movie.movie_id)"
              >
                <div class="top-poster">
                  <img v-if="movie.poster_url" :src="movie.poster_url" :alt="movie.title" />
                  <div v-else class="poster-placeholder">{{ placeholderText(movie) }}</div>
                  <span class="rank-badge">#{{ index + 1 }}</span>
                </div>
                <div class="top-copy">
                  <span class="rank-tag">{{ activeConfig.tag }}</span>
                  <h3>{{ movie.title }}</h3>
                  <p>{{ formatGenres(movie.genres) }}</p>
                  <div class="metric-line">
                    <strong>{{ getMetricMain(movie) }}</strong>
                    <span>{{ getMetricSub(movie) }}</span>
                  </div>
                  <button type="button">查看详情</button>
                </div>
              </article>
            </section>

            <section v-if="listMovies.length" class="surface-panel section-shell ranking-list-panel">
              <SectionHeader
                :title="listTitle"
                :subtitle="listSubtitle"
              />

              <div class="ranking-list">
                <article
                  v-for="(movie, index) in listMovies"
                  :key="movie.movie_id"
                  class="ranking-item"
                  @click="goToMovie(movie.movie_id)"
                >
                  <div class="list-rank">#{{ getListRank(index) }}</div>
                  <div class="list-poster">
                    <img v-if="movie.poster_url" :src="movie.poster_url" :alt="movie.title" />
                    <div v-else class="poster-placeholder poster-placeholder--small">
                      {{ placeholderText(movie) }}
                    </div>
                  </div>
                  <div class="list-copy">
                    <h4>{{ movie.title }}</h4>
                    <p>{{ formatGenres(movie.genres) }}</p>
                  </div>
                  <div class="list-metric">
                    <strong>{{ getMetricMain(movie) }}</strong>
                    <span>{{ getMetricSub(movie) }}</span>
                  </div>
                  <el-button plain @click.stop="goToMovie(movie.movie_id)">详情</el-button>
                </article>
              </div>
            </section>

            <div v-if="movieTotal > pageSize" class="pagination-wrap">
              <el-pagination
                v-model:current-page="page"
                :total="movieTotal"
                :page-size="pageSize"
                layout="prev, pager, next, jumper, total"
                @current-change="getRanking"
              />
            </div>
          </template>

          <EmptyState
            v-else
            mark="榜"
            title="当前榜单暂无电影"
            description="可以切换榜单或类型，查看其它电影排行。"
            action-text="查看全部类型"
            @action="switchGenre('')"
          />
        </div>
      </div>
    </PageContainer>
  </div>
</template>

<script>
export default {
  name: 'RankingView'
}
</script>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import EmptyState from '../components/common/EmptyState.vue'
import SectionHeader from '../components/common/SectionHeader.vue'
import AppHeader from '../components/layout/AppHeader.vue'
import PageContainer from '../components/layout/PageContainer.vue'
import request from '../utils/request'
import { loadUserInfo } from '../utils/auth'

const router = useRouter()

const rankingTabs = [
  {
    type: 'hot',
    label: '热门榜',
    short: '评分人数优先',
    title: '热门榜单',
    listTitle: '热门电影排行',
    tag: '本周热门'
  },
  {
    type: 'rating',
    label: '高分榜',
    short: '50 人评分起',
    title: '高分榜单',
    listTitle: '高分电影排行',
    tag: '口碑突出'
  },
  {
    type: 'favorite',
    label: '收藏榜',
    short: '收藏热度优先',
    title: '收藏榜单',
    listTitle: '收藏电影排行',
    tag: '收藏热度高'
  },
  {
    type: 'view',
    label: '浏览榜',
    short: '近期关注优先',
    title: '浏览榜单',
    listTitle: '浏览电影排行',
    tag: '近期关注度高'
  }
]

const userInfo = ref({})
const loading = ref(false)
const activeType = ref('hot')
const selectedGenre = ref('')
const genres = ref([])
const movies = ref([])
const movieTotal = ref(0)
const page = ref(1)
const pageSize = 20

const activeConfig = computed(() => {
  return rankingTabs.find(item => item.type === activeType.value) || rankingTabs[0]
})

const topMovies = computed(() => {
  if (page.value !== 1) return []
  return movies.value.slice(0, 3)
})

const listMovies = computed(() => {
  if (page.value !== 1) return movies.value
  return movies.value.slice(3)
})

const listTitle = computed(() => {
  if (page.value === 1) return activeConfig.value.listTitle
  return `${activeConfig.value.listTitle} · 第 ${page.value} 页`
})

const listSubtitle = computed(() => {
  const genreText = selectedGenre.value || '全部类型'
  return `${genreText} · 共 ${movieTotal.value} 部电影`
})

// 函数说明：处理「buildParams」相关逻辑。
const buildParams = () => {
  const params = {
    type: activeType.value,
    page: page.value,
    page_size: pageSize
  }
  if (selectedGenre.value) params.genre = selectedGenre.value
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

// 函数说明：处理「getRanking」相关逻辑。
const getRanking = async (targetPage = page.value) => {
  page.value = targetPage
  loading.value = true
  try {
    const res = await request.get('/ranking/list', {
      params: buildParams()
    })
    if (res.code === 200) {
      movies.value = res.data.list || []
      movieTotal.value = res.data.total || 0
    } else {
      ElMessage.error(res.msg || '获取排行榜失败')
    }
  } catch (error) {
    console.error('获取排行榜失败', error)
    ElMessage.error('获取排行榜失败')
  } finally {
    loading.value = false
  }
}

const switchRanking = type => {
  if (activeType.value === type) return
  activeType.value = type
  page.value = 1
  getRanking(1)
}

const switchGenre = genre => {
  selectedGenre.value = genre
  page.value = 1
  getRanking(1)
}

const formatNumber = value => {
  const num = Number(value || 0)
  return Number.isFinite(num) ? num.toLocaleString('zh-CN') : '0'
}

const formatRating = value => {
  const num = Number(value || 0)
  return Number.isFinite(num) && num > 0 ? num.toFixed(1) : '暂无'
}

const formatGenres = genresText => {
  if (!genresText) return '暂无类型信息'
  return genresText
    .split('|')
    .map(item => item.trim())
    .filter(Boolean)
    .slice(0, 4)
    .join(' · ')
}

const placeholderText = movie => {
  return (movie.title || '电影').slice(0, 2).toUpperCase()
}

const getMetricMain = movie => {
  if (activeType.value === 'rating') return `${formatRating(movie.avg_rating)} 分`
  if (activeType.value === 'favorite') return `${formatNumber(movie.favorite_count)} 收藏`
  if (activeType.value === 'view') return `${formatNumber(movie.view_count)} 浏览`
  return `${formatNumber(movie.rating_count)} 人评分`
}

const getMetricSub = movie => {
  if (activeType.value === 'rating') return `${formatNumber(movie.rating_count)} 人评分`
  if (activeType.value === 'favorite') return `${formatRating(movie.avg_rating)} 分`
  if (activeType.value === 'view') return `${formatRating(movie.avg_rating)} 分`
  return `${formatRating(movie.avg_rating)} 分`
}

const getListRank = index => {
  const pageOffset = (page.value - 1) * pageSize
  const topOffset = page.value === 1 ? topMovies.value.length : 0
  return pageOffset + topOffset + index + 1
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
  const user = await loadUserInfo()
  if (!user) {
    ElMessage.error('请先登录')
    router.push('/login')
    return
  }

  userInfo.value = user
  await Promise.all([getGenres(), getRanking()])
})
</script>

<style scoped>
.page-stack {
  display: grid;
  gap: 22px;
  margin-top: 24px;
}

.ranking-hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 24px;
  align-items: center;
  padding: 24px;
}

.hero-copy {
  display: grid;
  gap: 10px;
}

.hero-kicker {
  width: fit-content;
  padding: 7px 12px;
  border-radius: 999px;
  background: var(--color-primary-soft);
  color: var(--color-primary);
  font-size: 13px;
  font-weight: 600;
}

.hero-copy h2 {
  margin: 0;
  color: var(--color-primary-strong);
  font-family: var(--font-display);
  font-size: clamp(30px, 3vw, 46px);
  line-height: 1.08;
}

.hero-copy p {
  margin: 0;
  color: var(--color-text-soft);
  font-size: 16px;
}

.hero-status {
  min-width: 190px;
  display: grid;
  gap: 6px;
  padding: 18px 20px;
  border-radius: 20px;
  background: linear-gradient(145deg, rgba(22, 107, 117, 0.94), rgba(16, 78, 86, 0.92));
  color: #f7fbfb;
}

.hero-status span,
.hero-status small {
  opacity: 0.76;
}

.hero-status strong {
  font-family: var(--font-display);
  font-size: 34px;
  line-height: 1;
}

.ranking-tabs {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
  padding: 10px;
}

.ranking-tab {
  border: 0;
  min-height: 72px;
  display: grid;
  place-items: center;
  gap: 5px;
  padding: 12px;
  border-radius: 18px;
  background: transparent;
  color: var(--color-text-soft);
  cursor: pointer;
  transition: background 0.22s ease, color 0.22s ease, transform 0.22s ease;
}

.ranking-tab span {
  font-size: 17px;
  font-weight: 700;
}

.ranking-tab small {
  color: var(--color-text-faint);
}

.ranking-tab:hover,
.ranking-tab--active {
  transform: translateY(-1px);
  background: var(--color-primary-soft);
  color: var(--color-primary-strong);
}

.ranking-tab--active small {
  color: var(--color-primary);
}

.genre-strip {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 12px 14px;
  overflow-x: auto;
  scrollbar-width: none;
}

.genre-strip::-webkit-scrollbar {
  display: none;
}

.genre-label {
  flex: 0 0 auto;
  color: var(--color-primary-strong);
  font-size: 13px;
  font-weight: 700;
}

.genre-chip {
  flex: 0 0 auto;
  border: 1px solid rgba(22, 107, 117, 0.14);
  min-height: 34px;
  padding: 7px 13px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.78);
  color: var(--color-text-soft);
  cursor: pointer;
  transition: background 0.2s ease, color 0.2s ease, border-color 0.2s ease;
}

.genre-chip:hover,
.genre-chip--active {
  border-color: rgba(22, 107, 117, 0.38);
  background: var(--color-primary-soft);
  color: var(--color-primary-strong);
}

.ranking-content {
  min-height: 360px;
  display: grid;
  gap: 22px;
}

.top-grid {
  display: grid;
  grid-template-columns: 1.24fr 1fr 1fr;
  gap: 18px;
}

.top-card {
  display: grid;
  grid-template-rows: auto 1fr;
  gap: 14px;
  min-width: 0;
  padding: 14px;
  border-radius: var(--radius-xl);
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid rgba(255, 255, 255, 0.76);
  box-shadow: var(--shadow-soft);
  cursor: pointer;
  transition: transform 0.22s ease, box-shadow 0.22s ease;
}

.top-card:hover {
  transform: translateY(-3px);
  box-shadow: var(--shadow-hover);
}

.top-card--first {
  background:
    radial-gradient(circle at 20% 10%, rgba(207, 124, 52, 0.2), transparent 34%),
    linear-gradient(145deg, rgba(22, 107, 117, 0.96), rgba(16, 78, 86, 0.94));
  color: #f7fbfb;
}

.top-poster {
  position: relative;
  aspect-ratio: 0.74;
  border-radius: 18px;
  overflow: hidden;
  background: linear-gradient(180deg, rgba(22, 107, 117, 0.14), rgba(16, 47, 54, 0.72));
}

.top-card--first .top-poster {
  aspect-ratio: 0.82;
}

.top-poster img,
.poster-placeholder {
  width: 100%;
  height: 100%;
}

.top-poster img {
  display: block;
  object-fit: cover;
}

.poster-placeholder {
  display: grid;
  place-items: center;
  color: rgba(255, 255, 255, 0.86);
  font-family: var(--font-display);
  font-size: 32px;
  letter-spacing: 0.08em;
}

.poster-placeholder--small {
  font-size: 18px;
}

.rank-badge {
  position: absolute;
  left: 12px;
  top: 12px;
  display: inline-flex;
  align-items: center;
  min-height: 34px;
  padding: 7px 11px;
  border-radius: 999px;
  background: rgba(18, 29, 37, 0.68);
  color: #fff;
  font-weight: 800;
  backdrop-filter: blur(10px);
}

.top-copy {
  display: grid;
  gap: 9px;
  align-content: start;
}

.rank-tag {
  width: fit-content;
  padding: 6px 10px;
  border-radius: 999px;
  background: var(--color-accent-soft);
  color: #9f571c;
  font-size: 12px;
  font-weight: 700;
}

.top-card--first .rank-tag {
  background: rgba(255, 255, 255, 0.16);
  color: #fff8f0;
}

.top-copy h3 {
  margin: 0;
  color: var(--color-text);
  font-size: clamp(18px, 1.7vw, 26px);
  line-height: 1.25;
}

.top-card--first .top-copy h3 {
  color: #fff;
}

.top-copy p {
  margin: 0;
  min-height: 40px;
  color: var(--color-text-soft);
  line-height: 1.55;
}

.top-card--first .top-copy p {
  color: rgba(247, 251, 251, 0.78);
}

.metric-line {
  display: flex;
  align-items: baseline;
  gap: 10px;
  flex-wrap: wrap;
}

.metric-line strong {
  color: var(--color-primary-strong);
  font-family: var(--font-display);
  font-size: 22px;
}

.metric-line span {
  color: var(--color-text-faint);
}

.top-card--first .metric-line strong,
.top-card--first .metric-line span {
  color: #fff;
}

.top-copy button {
  width: fit-content;
  border: 1px solid rgba(22, 107, 117, 0.18);
  padding: 8px 13px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.74);
  color: var(--color-primary-strong);
  cursor: pointer;
  font-weight: 700;
}

.top-card--first .top-copy button {
  border-color: rgba(255, 255, 255, 0.22);
  background: rgba(255, 255, 255, 0.16);
  color: #fff;
}

.ranking-list-panel {
  display: grid;
}

.ranking-list {
  display: grid;
  gap: 10px;
}

.ranking-item {
  display: grid;
  grid-template-columns: 62px 64px minmax(0, 1fr) minmax(130px, auto) auto;
  gap: 14px;
  align-items: center;
  min-height: 88px;
  padding: 10px 12px;
  border: 1px solid rgba(16, 47, 54, 0.08);
  border-radius: 18px;
  background: rgba(247, 251, 251, 0.68);
  cursor: pointer;
  transition: transform 0.2s ease, border-color 0.2s ease, background 0.2s ease;
}

.ranking-item:hover {
  transform: translateY(-1px);
  border-color: rgba(22, 107, 117, 0.24);
  background: rgba(255, 255, 255, 0.92);
}

.list-rank {
  color: var(--color-primary-strong);
  font-family: var(--font-display);
  font-size: 22px;
}

.list-poster {
  width: 58px;
  aspect-ratio: 0.72;
  border-radius: 12px;
  overflow: hidden;
  background: linear-gradient(180deg, rgba(22, 107, 117, 0.14), rgba(16, 47, 54, 0.72));
}

.list-poster img {
  width: 100%;
  height: 100%;
  display: block;
  object-fit: cover;
}

.list-copy {
  min-width: 0;
  display: grid;
  gap: 5px;
}

.list-copy h4 {
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--color-text);
  font-size: 16px;
}

.list-copy p {
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--color-text-soft);
  font-size: 13px;
}

.list-metric {
  display: grid;
  gap: 4px;
  justify-items: end;
}

.list-metric strong {
  color: var(--color-primary-strong);
  font-size: 15px;
}

.list-metric span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 4px;
}

@media (max-width: 1180px) {
  .top-grid {
    grid-template-columns: 1fr;
  }

  .top-card {
    grid-template-columns: 150px minmax(0, 1fr);
    grid-template-rows: initial;
  }

  .top-card--first {
    grid-template-columns: 180px minmax(0, 1fr);
  }
}

@media (max-width: 900px) {
  .ranking-hero {
    grid-template-columns: 1fr;
  }

  .ranking-tabs {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .ranking-item {
    grid-template-columns: 52px 58px minmax(0, 1fr);
  }

  .list-metric,
  .ranking-item .el-button {
    grid-column: 3;
    justify-self: start;
  }

  .list-metric {
    justify-items: start;
  }
}

@media (max-width: 640px) {
  .ranking-hero {
    padding: 20px;
  }

  .top-card,
  .top-card--first {
    grid-template-columns: 110px minmax(0, 1fr);
  }

  .top-copy p {
    min-height: initial;
  }

  .ranking-tabs {
    grid-template-columns: 1fr;
  }
}
</style>
