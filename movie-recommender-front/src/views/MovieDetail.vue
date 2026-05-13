<!-- 文件说明：前端页面组件：MovieDetail 页面，负责对应业务页面的展示与交互。 -->
<template>
  <div class="movie-detail-page">
    <PageContainer>
      <AppHeader
        :user="userInfo"
        active-path=""
        title="电影推荐"
        subtitle="电影详情"
        @logout="handleLogout"
      />

      <div class="detail-stack" v-loading="loading">
        <section class="surface-panel detail-hero">
          <div class="detail-hero__back">
            <el-button plain @click="goBack">
              <el-icon><ArrowLeft /></el-icon>
              返回内容流
            </el-button>
          </div>

          <div class="detail-hero__content">
            <div class="detail-poster">
              <img v-if="movie.poster_url" :src="movie.poster_url" :alt="movie.title" />
              <div v-else class="detail-poster__placeholder">
                <el-icon size="96"><Film /></el-icon>
              </div>
            </div>

            <div class="detail-copy">
              <h1>{{ movie.title }}</h1>
              <p class="detail-copy__genres">{{ formatGenres(movie.genres) }}</p>

              <div class="detail-stats">
                <div class="detail-stat">
                  <span>综合评分</span>
                  <strong>{{ movie.avg_rating || '暂无' }}</strong>
                  <small>{{ movie.rating_count || 0 }} 人评分</small>
                </div>
                <div class="detail-stat">
                  <span>我的评分</span>
                  <strong>{{ movie.user_rating || '未评分' }}</strong>
                  <small>10 分制</small>
                </div>
                <div class="detail-stat">
                  <span>浏览次数</span>
                  <strong class="mono-data">{{ movie.view_count || 0 }}</strong>
                  <small>详情访问热度</small>
                </div>
              </div>

              <div class="detail-rates">
                <div class="detail-rates__item">
                  <span>平台评分</span>
                  <el-rate :model-value="Number(movie.avg_rating || 0)" :max="10" allow-half disabled />
                </div>
                <div v-if="movie.user_rating" class="detail-rates__item">
                  <span>我的评分</span>
                  <el-rate :model-value="Number(movie.user_rating)" :max="10" allow-half disabled />
                </div>
              </div>

              <dl class="detail-meta">
                <div>
                  <dt>上映年份</dt>
                  <dd>{{ movie.release_date || '未知' }}</dd>
                </div>
                <div>
                  <dt>导演</dt>
                  <dd>{{ movie.director || '未知' }}</dd>
                </div>
                <div>
                  <dt>主演</dt>
                  <dd>{{ formatActors(movie.actors) }}</dd>
                </div>
              </dl>

              <div class="detail-actions">
                <el-button :type="movie.is_favorite ? 'warning' : 'default'" size="large" @click="toggleFavorite">
                  <el-icon><Star /></el-icon>
                  {{ movie.is_favorite ? '已收藏' : '收藏电影' }} ({{ movie.favorite_count || 0 }})
                </el-button>
                <el-button type="primary" size="large" @click="showRatingDialog">
                  <el-icon><Edit /></el-icon>
                  {{ movie.user_rating ? '修改评分' : '我要评分' }}
                </el-button>
              </div>
            </div>
          </div>
        </section>

        <section class="surface-panel section-shell">
          <SectionHeader title="剧情简介" />
          <p class="description">{{ movie.description || '暂无剧情简介。' }}</p>
        </section>

        <section class="surface-panel section-shell">
          <SectionHeader title="观看方式" :subtitle="watchSourcesSubtitle" />

          <div v-loading="watchSourcesLoading" class="watch-options">
            <div v-if="watchSources.length" class="watch-provider-state">
              <div class="watch-region-banner">
                <span>已配置 {{ watchSources.length }} 个观看入口</span>
                <small>由后台手动维护，平台片源可能随版权变化</small>
              </div>

              <div class="provider-grid">
                <button
                  v-for="source in watchSources"
                  :key="source.id"
                  type="button"
                  class="provider-card"
                  @click="openExternal(source.platform_url)"
                >
                  <span class="provider-logo provider-logo--text">
                    {{ source.platform_name?.slice(0, 1) || '看' }}
                  </span>
                  <span class="provider-copy">
                    <strong>{{ sourceActionText(source) }}</strong>
                    <small>{{ source.note || sourceTypeLabel(source.source_type) }}</small>
                  </span>
                </button>
              </div>
            </div>

            <div v-else class="watch-empty">
              <strong>暂无可用观看入口</strong>
              <p>后台还没有为这部电影配置观看来源。</p>
            </div>
          </div>
        </section>

        <section class="surface-panel section-shell">
          <SectionHeader title="相关电影" />
          <div v-if="similarMovies.length" class="movie-grid">
            <MovieCard
              v-for="item in similarMovies"
              :key="item.movie_id"
              :movie="item"
              badge="相似推荐"
              reason="基于内容相似度"
              @select="goToMovie(item.movie_id)"
            />
          </div>
          <div v-else class="empty-note">当前没有可展示的相似电影。</div>
        </section>

        <section class="surface-panel section-shell">
          <SectionHeader :title="`TMDB影评 (${externalReviewTotal})`" :subtitle="externalReviewHint" />

          <div v-loading="externalReviewsLoading" class="external-review-list">
            <article v-for="review in externalReviews" :key="review.review_id" class="external-review-item">
              <div class="external-review-item__head">
                <div class="comment-user">
                  <el-avatar :size="36">{{ review.author?.charAt(0) || 'T' }}</el-avatar>
                  <div>
                    <strong>{{ review.author || 'TMDB用户' }}</strong>
                    <span>{{ review.publish_time || '时间未知' }}</span>
                  </div>
                </div>
                <el-tag size="small" effect="plain">{{ review.language || '未知语种' }}</el-tag>
              </div>
              <p>{{ review.content }}</p>
              <div v-if="review.url" class="external-review-item__foot">
                <a :href="review.url" target="_blank" rel="noopener noreferrer">查看原文</a>
              </div>
            </article>
          </div>

          <div v-if="!externalReviewsLoading && !externalReviews.length" class="empty-note">
            当前没有可展示的 TMDB 影评，部分电影可能只有少量或非中文评论。
          </div>

          <div v-if="externalReviewTotal > 5" class="pagination-wrap">
            <el-pagination
              v-model:current-page="externalReviewPage"
              :total="externalReviewTotal"
              :page-size="5"
              layout="prev, pager, next, jumper"
              @current-change="getExternalReviews"
            />
          </div>
        </section>

        <section class="surface-panel section-shell">
          <SectionHeader :title="`用户评论 (${commentTotal})`" subtitle="新评论会先进入待审核状态，审核通过后公开展示。" />

          <div class="comment-editor">
            <el-input
              v-model="commentContent"
              type="textarea"
              :rows="3"
              maxlength="500"
              show-word-limit
              placeholder="写下你对这部电影的看法"
            />
            <el-button type="primary" @click="submitComment">发表评论</el-button>
          </div>

          <div v-if="comments.length" class="comment-list">
            <article v-for="comment in comments" :key="comment.id" class="comment-item">
              <div class="comment-item__head">
                <div class="comment-user">
                  <el-avatar :size="40">{{ comment.nickname?.charAt(0) || '匿' }}</el-avatar>
                  <div>
                    <strong>{{ comment.nickname || '匿名用户' }}</strong>
                    <span>{{ comment.create_time }}</span>
                  </div>
                </div>
              </div>
              <p>{{ comment.content }}</p>
            </article>
          </div>
          <div v-else class="empty-note">还没有公开评论，欢迎成为第一位留言的人。</div>

          <div v-if="commentTotal > 5" class="pagination-wrap">
            <el-pagination
              v-model:current-page="commentPage"
              :total="commentTotal"
              :page-size="5"
              layout="prev, pager, next, jumper"
              @current-change="getComments"
            />
          </div>
        </section>
      </div>
    </PageContainer>

    <el-dialog v-model="ratingDialogVisible" title="为电影评分" width="520px">
      <div class="rating-dialog">
        <p class="rating-dialog__title">{{ movie.title }}</p>
        <div class="rating-input-main">
          <span class="label">请输入评分</span>
          <el-input-number
            v-model="userRating"
            :min="0.5"
            :max="10"
            :step="0.5"
            :precision="1"
            controls-position="right"
            style="width: 180px"
            size="large"
          />
          <span class="unit">/ 10</span>
        </div>

        <div class="quick-ratings">
          <span class="label">快捷选择</span>
          <div class="rating-buttons">
            <el-button
              v-for="score in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]"
              :key="score"
              :type="userRating === score ? 'primary' : 'default'"
              size="small"
              @click="userRating = score"
            >
              {{ score }}
            </el-button>
          </div>
        </div>

        <div class="rating-tips">
          <el-tag size="small" type="info">0.5 - 2.0: 较差</el-tag>
          <el-tag size="small" type="info">2.5 - 4.0: 一般</el-tag>
          <el-tag size="small" type="info">4.5 - 6.0: 推荐</el-tag>
          <el-tag size="small" type="success">6.5 - 8.0: 很好</el-tag>
          <el-tag size="small" type="warning">8.5 - 10: 神作</el-tag>
        </div>
      </div>
      <template #footer>
        <el-button @click="ratingDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitRating">提交评分</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
export default {
  name: 'MovieDetailView'
}
</script>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, Edit, Film, Star } from '@element-plus/icons-vue'
import MovieCard from '../components/movie/MovieCard.vue'
import SectionHeader from '../components/common/SectionHeader.vue'
import AppHeader from '../components/layout/AppHeader.vue'
import PageContainer from '../components/layout/PageContainer.vue'
import request from '../utils/request'
import { loadUserInfo } from '../utils/auth'

const router = useRouter()
const route = useRoute()

const userInfo = ref({})
const movie = ref({})
const loading = ref(true)
const similarMovies = ref([])
const comments = ref([])
const commentPage = ref(1)
const commentTotal = ref(0)
const externalReviews = ref([])
const externalReviewPage = ref(1)
const externalReviewTotal = ref(0)
const externalReviewLanguage = ref('zh-CN')
const externalReviewsLoading = ref(false)
const watchSourcesLoading = ref(false)
const watchSources = ref([])
const commentContent = ref('')
const ratingDialogVisible = ref(false)
const userRating = ref(0)

const externalReviewHint = computed(() => {
  if (externalReviewLanguage.value?.toLowerCase() === 'zh-cn') {
    return '优先展示中文影评'
  }
  return '当前暂无中文影评，已展示其他语种'
})

const watchSourcesSubtitle = computed(() => {
  if (watchSourcesLoading.value) return '正在读取后台维护的观看来源'
  if (watchSources.value.length) return '点击平台入口后会打开对应网站'
  return '暂无可用观看入口'
})

// 函数说明：处理「goBack」相关逻辑。
const goBack = () => {
  if (window.history.length > 1) {
    router.back()
    return
  }
  router.push('/home')
}

// 函数说明：处理「handleLogout」相关逻辑。
const handleLogout = () => {
  request.post('/user/logout').finally(() => {
    localStorage.removeItem('userInfo')
    ElMessage.success('已退出登录')
    router.push('/login')
  })
}

const goToMovie = movieId => {
  router.push(`/movie/${movieId}`)
}

const formatGenres = genres => {
  if (!genres) return '暂无类型信息'
  return genres.split('|').join(' · ')
}

const formatActors = actors => {
  if (!actors) return '未知'
  return actors.split('|').join(' · ')
}

// 函数说明：处理「getMovieDetail」相关逻辑。
const getMovieDetail = async () => {
  const movieId = route.params.id
  if (!movieId) return

  loading.value = true
  try {
    const res = await request.get(`/movie/detail/${movieId}`)
    if (res.code === 200) {
      movie.value = res.data || {}
      await request.post('/interact/history', { movie_id: movieId })
    } else {
      ElMessage.error(res.msg || '获取电影详情失败')
    }
  } catch (error) {
    console.error('获取电影详情失败', error)
    ElMessage.error('获取电影详情失败')
  } finally {
    loading.value = false
  }
}

// 函数说明：处理「getSimilarMovies」相关逻辑。
const getSimilarMovies = async () => {
  const movieId = route.params.id
  if (!movieId) return

  try {
    const res = await request.get(`/recommend/similar/${movieId}`, { params: { top_n: 6 } })
    if (res.code === 200) {
      similarMovies.value = res.data || []
    }
  } catch (error) {
    console.error('获取相似电影失败', error)
  }
}

// 函数说明：处理「getComments」相关逻辑。
const getComments = async (page = commentPage.value) => {
  const movieId = route.params.id
  if (!movieId) return
  commentPage.value = page

  try {
    const res = await request.get(`/interact/comments/${movieId}`, {
      params: { page: commentPage.value, page_size: 5 }
    })
    if (res.code === 200) {
      comments.value = res.data.list || []
      commentTotal.value = res.data.total || 0
    }
  } catch (error) {
    console.error('获取评论失败', error)
  }
}

// 函数说明：处理「getExternalReviews」相关逻辑。
const getExternalReviews = async (page = externalReviewPage.value) => {
  const movieId = route.params.id
  if (!movieId) return
  externalReviewPage.value = page

  externalReviewsLoading.value = true
  try {
    const res = await request.get(`/movie/external-reviews/${movieId}`, {
      params: {
        page: externalReviewPage.value,
        page_size: 5,
        language: 'zh-CN',
        fallback: 1
      }
    })
    if (res.code === 200) {
      externalReviews.value = res.data?.list || []
      externalReviewTotal.value = res.data?.total || externalReviews.value.length
      externalReviewLanguage.value = res.data?.language || 'zh-CN'
      return
    }
    externalReviews.value = []
    externalReviewTotal.value = 0
  } catch (error) {
    console.error('获取 TMDB 影评失败', error)
    externalReviews.value = []
    externalReviewTotal.value = 0
  } finally {
    externalReviewsLoading.value = false
  }
}

// 函数说明：处理「getWatchSources」相关逻辑。
const getWatchSources = async () => {
  const movieId = route.params.id
  if (!movieId) return

  watchSourcesLoading.value = true
  try {
    const res = await request.get(`/movie/watch-sources/${movieId}`)
    if (res.code === 200) {
      watchSources.value = res.data || []
      return
    }
    watchSources.value = []
  } catch (error) {
    console.error('获取观看方式失败', error)
    watchSources.value = []
  } finally {
    watchSourcesLoading.value = false
  }
}

const sourceTypeLabel = type => {
  const map = {
    watch: '直接播放页',
    search: '平台搜索页',
    homepage: '平台官网'
  }
  return map[type] || '观看入口'
}

const sourceActionText = source => {
  if (source.source_type === 'watch') return `去 ${source.platform_name} 观看`
  if (source.source_type === 'homepage') return `访问 ${source.platform_name}`
  return `去 ${source.platform_name} 搜索`
}

const openExternal = url => {
  if (!url) return
  window.open(url, '_blank', 'noopener,noreferrer')
}

// 函数说明：处理「toggleFavorite」相关逻辑。
const toggleFavorite = async () => {
  try {
    const res = await request.post('/interact/favorite/toggle', { movie_id: movie.value.movie_id })
    if (res.code === 200) {
      movie.value.is_favorite = res.data.is_favorite
      movie.value.favorite_count = Math.max(
        0,
        Number(movie.value.favorite_count || 0) + (res.data.is_favorite ? 1 : -1)
      )
      ElMessage.success(res.msg || '操作成功')
    }
  } catch (error) {
    console.error('切换收藏失败', error)
    ElMessage.error('操作失败')
  }
}

// 函数说明：处理「showRatingDialog」相关逻辑。
const showRatingDialog = () => {
  userRating.value = movie.value.user_rating || 0
  ratingDialogVisible.value = true
}

// 函数说明：处理「submitRating」相关逻辑。
const submitRating = async () => {
  if (userRating.value <= 0) {
    ElMessage.warning('请选择评分')
    return
  }

  try {
    const res = await request.post('/interact/rate', {
      movie_id: movie.value.movie_id,
      rating: userRating.value
    })
    if (res.code === 200) {
      ElMessage.success('评分成功')
      movie.value.user_rating = userRating.value
      ratingDialogVisible.value = false
      getMovieDetail()
    } else {
      ElMessage.error(res.msg || '评分失败')
    }
  } catch (error) {
    console.error('提交评分失败', error)
    ElMessage.error('评分失败')
  }
}

// 函数说明：处理「submitComment」相关逻辑。
const submitComment = async () => {
  if (!commentContent.value.trim()) {
    ElMessage.warning('请输入评论内容')
    return
  }

  try {
    const res = await request.post('/interact/comment', {
      movie_id: movie.value.movie_id,
      content: commentContent.value
    })
    if (res.code === 200) {
      ElMessage.success(res.msg || '评论提交成功')
      commentContent.value = ''
      commentPage.value = 1
      getComments()
    }
  } catch (error) {
    console.error('提交评论失败', error)
    ElMessage.error('评论提交失败')
  }
}

watch(
  () => route.params.id,
  movieId => {
    if (!movieId) return
    commentPage.value = 1
    externalReviewPage.value = 1
    getMovieDetail()
    getWatchSources()
    getSimilarMovies()
    getExternalReviews()
    getComments()
  }
)

onMounted(async () => {
  const user = await loadUserInfo()
  if (!user) {
    ElMessage.error('请先登录')
    router.push('/login')
    return
  }

  userInfo.value = user
  getMovieDetail()
  getWatchSources()
  getSimilarMovies()
  getExternalReviews()
  getComments()
})
</script>
<style scoped>
.detail-stack {
  display: grid;
  gap: 24px;
  margin-top: 24px;
}

.detail-hero {
  display: grid;
  gap: 24px;
  padding: 30px;
}

.detail-hero__content {
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  gap: 28px;
}

.detail-poster {
  border-radius: 28px;
  overflow: hidden;
  background: linear-gradient(180deg, rgba(20, 107, 115, 0.18), rgba(12, 52, 59, 0.82));
  box-shadow: var(--shadow-card);
}

.detail-poster img,
.detail-poster__placeholder {
  width: 100%;
  height: 100%;
}

.detail-poster img {
  display: block;
  object-fit: cover;
}

.detail-poster__placeholder {
  min-height: 420px;
  display: grid;
  place-items: center;
  color: rgba(255, 255, 255, 0.8);
}

.detail-copy {
  display: grid;
  align-content: start;
  gap: 18px;
}

.detail-copy__eyebrow {
  color: var(--color-secondary);
  font-size: 12px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.detail-copy h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: clamp(34px, 4vw, 52px);
  line-height: 0.96;
}

.detail-copy__genres {
  margin: 0;
  color: var(--color-text-soft);
  font-size: 16px;
  line-height: 1.7;
}

.detail-stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
}

.detail-stat {
  padding: 18px;
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.72);
}

.detail-stat span,
.detail-meta dt {
  color: var(--color-text-faint);
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.detail-stat strong {
  display: block;
  margin: 10px 0 6px;
  font-size: 28px;
}

.detail-stat small {
  color: var(--color-text-soft);
}

.detail-rates {
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
}

.detail-rates__item {
  display: grid;
  gap: 8px;
}

.detail-rates__item span {
  color: var(--color-text-soft);
  font-size: 13px;
}

.detail-meta {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin: 0;
}

.detail-meta div {
  display: grid;
  gap: 8px;
}

.detail-meta dd {
  margin: 0;
  line-height: 1.7;
}

.detail-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
}

.description {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.9;
}

.watch-options {
  min-height: 120px;
  display: grid;
  gap: 16px;
}

.watch-provider-state {
  display: grid;
  gap: 16px;
}

.watch-region-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 14px;
  border-radius: 18px;
  background: var(--color-primary-soft);
}

.watch-region-banner span {
  color: var(--color-primary-strong);
  font-weight: 700;
}

.watch-region-banner small {
  color: var(--color-text-soft);
}

.provider-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
}

.provider-card {
  border: 1px solid rgba(22, 107, 117, 0.12);
  min-height: 82px;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.74);
  color: var(--color-text);
  cursor: pointer;
  text-align: left;
  transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
}

.provider-card:hover:not(:disabled) {
  transform: translateY(-2px);
  border-color: rgba(22, 107, 117, 0.28);
  box-shadow: var(--shadow-card);
}

.provider-card:disabled {
  cursor: not-allowed;
  opacity: 0.62;
}

.provider-logo {
  width: 46px;
  height: 46px;
  flex: 0 0 46px;
  display: grid;
  place-items: center;
  border-radius: 14px;
  overflow: hidden;
  background: linear-gradient(145deg, rgba(22, 107, 117, 0.95), rgba(16, 78, 86, 0.92));
  color: #fff;
  font-weight: 800;
}

.provider-logo img {
  width: 100%;
  height: 100%;
  display: block;
  object-fit: cover;
}

.provider-copy {
  min-width: 0;
  display: grid;
  gap: 5px;
}

.provider-copy strong {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--color-primary-strong);
}

.provider-copy small {
  color: var(--color-text-soft);
}

.watch-fallback-card,
.watch-empty {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 18px 20px;
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.72);
}

.watch-fallback-card strong,
.watch-empty strong {
  display: block;
  margin-bottom: 6px;
  color: var(--color-primary-strong);
  font-size: 18px;
}

.watch-fallback-card p,
.watch-empty p {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.7;
}

.movie-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 22px;
}

.external-review-list {
  display: grid;
  gap: 14px;
  margin-top: 2px;
}

.external-review-item {
  padding: 18px 20px;
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.72);
  display: grid;
  gap: 10px;
}

.external-review-item__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.external-review-item p {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.8;
  display: -webkit-box;
  -webkit-line-clamp: 4;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.external-review-item__foot a {
  color: var(--color-primary-strong);
  font-size: 13px;
  text-decoration: none;
}

.external-review-item__foot a:hover {
  text-decoration: underline;
}

.comment-editor {
  display: grid;
  gap: 12px;
}

.comment-list {
  display: grid;
  gap: 14px;
  margin-top: 20px;
}

.comment-item {
  padding: 20px;
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.7);
}

.comment-item__head {
  margin-bottom: 12px;
}

.comment-user {
  display: flex;
  align-items: center;
  gap: 12px;
}

.comment-user strong {
  display: block;
  margin-bottom: 4px;
}

.comment-user span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.comment-item p,
.empty-note {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.8;
}

.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 28px;
}

.rating-dialog {
  display: grid;
  gap: 20px;
  text-align: center;
}

.rating-dialog__title {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
}

.rating-input-main {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 10px;
}

.label,
.unit {
  color: var(--color-text-soft);
}

.quick-ratings {
  display: grid;
  gap: 12px;
}

.rating-buttons,
.rating-tips {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
}

@media (max-width: 1200px) {
  .movie-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .provider-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 1024px) {
  .detail-hero__content,
  .detail-stats,
  .detail-meta {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .movie-grid {
    grid-template-columns: 1fr;
  }

  .provider-grid {
    grid-template-columns: 1fr;
  }

  .watch-region-banner,
  .watch-fallback-card,
  .watch-empty {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>

