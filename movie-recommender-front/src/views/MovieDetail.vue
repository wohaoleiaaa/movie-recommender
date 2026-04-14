<template>
  <div class="movie-detail-page">
    <PageContainer>
      <AppHeader
        :user="userInfo"
        active-path=""
        title="Movie Recommender"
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
              <span class="detail-copy__eyebrow">Movie Profile</span>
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
                <el-button
                  :type="movie.is_favorite ? 'warning' : 'default'"
                  size="large"
                  @click="toggleFavorite"
                >
                  <el-icon><Star /></el-icon>
                  {{ movie.is_favorite ? '已收藏' : '收藏电影' }}
                  ({{ movie.favorite_count || 0 }})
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
          <SectionHeader
            eyebrow="Synopsis"
            title="剧情简介"
            subtitle="详情页继续承担内容展示和交互转化，不只是一张静态信息卡。"
          />
          <p class="description">{{ movie.description || '暂无剧情简介。' }}</p>
        </section>

        <section class="surface-panel section-shell">
          <SectionHeader
            eyebrow="Similar Movies"
            title="相关电影"
            subtitle="相似电影卡片沿用统一视觉体系，海报缺失时也会有一致的占位展示。"
          />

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
          <SectionHeader
            eyebrow="Comments"
            :title="`用户评论 (${commentTotal})`"
            subtitle="新评论会先进入待审核状态，审核通过后才会出现在公开评论区。"
          />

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
                  <el-avatar :size="40">{{ comment.nickname?.charAt(0) || 'U' }}</el-avatar>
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

          <div v-if="commentTotal > 10" class="pagination-wrap">
            <el-pagination
              v-model:current-page="commentPage"
              :total="commentTotal"
              :page-size="10"
              layout="prev, pager, next"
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
import { onMounted, ref, watch } from 'vue'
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
const commentContent = ref('')
const ratingDialogVisible = ref(false)
const userRating = ref(0)

const goBack = () => {
  if (window.history.length > 1) {
    router.back()
    return
  }
  router.push('/home')
}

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

const getMovieDetail = async () => {
  const movieId = route.params.id
  if (!movieId) return

  loading.value = true
  try {
    const res = await request.get(`/movie/detail/${movieId}`)
    if (res.code === 200) {
      movie.value = res.data || {}
      await request.post('/interact/history', {
        movie_id: movieId
      })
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

const getSimilarMovies = async () => {
  const movieId = route.params.id
  if (!movieId) return

  try {
    const res = await request.get(`/recommend/similar/${movieId}`, {
      params: { top_n: 6 }
    })
    if (res.code === 200) {
      similarMovies.value = res.data || []
    }
  } catch (error) {
    console.error('获取相似电影失败', error)
  }
}

const getComments = async () => {
  const movieId = route.params.id
  if (!movieId) return

  try {
    const res = await request.get(`/interact/comments/${movieId}`, {
      params: {
        page: commentPage.value,
        page_size: 10
      }
    })
    if (res.code === 200) {
      comments.value = res.data.list || []
      commentTotal.value = res.data.total || 0
    }
  } catch (error) {
    console.error('获取评论失败', error)
  }
}

const toggleFavorite = async () => {
  try {
    const res = await request.post('/interact/favorite/toggle', {
      movie_id: movie.value.movie_id
    })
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

const showRatingDialog = () => {
  userRating.value = movie.value.user_rating || 0
  ratingDialogVisible.value = true
}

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
    getMovieDetail()
    getSimilarMovies()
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
  getSimilarMovies()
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

.movie-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 22px;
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
}
</style>
