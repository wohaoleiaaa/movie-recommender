<template>
  <div class="movie-detail-page">
    <el-container>
      <!-- 顶部导航 -->
      <el-header class="header">
        <div class="header-left">
          <el-button @click="goBack" type="text" style="color: #fff">
            <el-icon><ArrowLeft /></el-icon> 返回
          </el-button>
          <h2>电影详情</h2>
        </div>
        <div class="header-right">
          <div class="nav-buttons">
            <el-button 
              @click="router.push('/home')"
              plain
            >
              首页
            </el-button>
            <el-button 
              @click="router.push('/recommend')"
              plain
            >
              推荐
            </el-button>
            <el-button 
              @click="router.push('/user-info')"
              plain
            >
              我的
            </el-button>
            <el-button 
              v-if="userInfo.role === 1"
              @click="router.push('/admin')"
              plain
            >
              管理后台
            </el-button>
          </div>
          <span class="user-name">{{ userInfo.nickname || userInfo.username }}</span>
          <el-button @click="handleLogout" type="danger" size="small">退出</el-button>
        </div>
      </el-header>

      <el-main class="main" v-loading="loading">
        <!-- 电影基本信息 -->
        <el-card class="info-card">
          <el-row :gutter="30">
            <el-col :span="6">
              <div class="movie-poster">
                <img v-if="movie.poster_url" :src="movie.poster_url" :alt="movie.title" />
                <div v-else class="no-poster">
                  <el-icon size="100"><Film /></el-icon>
                </div>
              </div>
            </el-col>
            <el-col :span="18">
              <div class="movie-info">
                <h1 class="movie-title">{{ movie.title }}</h1>
                
                <div class="movie-meta">
                  <div class="rating-section">
                    <div class="avg-rating">
                      <span class="rating-value">{{ movie.avg_rating || '暂无' }}</span>
                      <el-rate :model-value="movie.avg_rating" :max="10" disabled />
                      <span class="rating-count">{{ movie.rating_count || 0 }} 人评分</span>
                    </div>
                    <div class="user-rating" v-if="movie.user_rating">
                      <span>我的评分：</span>
                      <el-rate :model-value="movie.user_rating" :max="10" disabled />
                    </div>
                  </div>
                </div>

                <el-descriptions :column="2" border class="movie-desc">
                  <el-descriptions-item label="类型">{{ formatGenres(movie.genres) }}</el-descriptions-item>
                  <el-descriptions-item label="上映年份">{{ movie.release_date || '未知' }}</el-descriptions-item>
                  <el-descriptions-item label="导演">{{ movie.director || '未知' }}</el-descriptions-item>
                  <el-descriptions-item label="浏览次数">{{ movie.view_count || 0 }}</el-descriptions-item>
                  <el-descriptions-item label="主演" :span="2">{{ formatActors(movie.actors) }}</el-descriptions-item>
                </el-descriptions>

                <div class="action-buttons">
                  <el-button
                    :type="movie.is_favorite ? 'warning' : 'default'"
                    size="large"
                    @click="toggleFavorite"
                  >
                    <el-icon><Star /></el-icon>
                    {{ movie.is_favorite ? '已收藏' : '收藏' }}
                    ({{ movie.favorite_count || 0 }})
                  </el-button>
                  <el-button type="primary" size="large" @click="showRatingDialog">
                    <el-icon><Edit /></el-icon>
                    {{ movie.user_rating ? '修改评分' : '我要评分' }}
                  </el-button>
                </div>
              </div>
            </el-col>
          </el-row>
        </el-card>

        <!-- 剧情简介 -->
        <el-card class="section-card">
          <template #header><span class="section-title">剧情简介</span></template>
          <p class="description">{{ movie.description || '暂无剧情简介' }}</p>
        </el-card>

        <!-- 相似电影推荐 -->
        <el-card class="section-card">
          <template #header><span class="section-title">相似电影推荐</span></template>
          <el-row :gutter="20">
            <el-col :span="4" v-for="item in similarMovies" :key="item.movie_id">
              <div class="similar-movie" @click="goToMovie(item.movie_id)">
                <div class="poster">
                  <img v-if="item.poster_url" :src="item.poster_url" :alt="item.title" />
                  <div v-else class="no-poster small"><el-icon size="30"><Film /></el-icon></div>
                  <div class="rating">
                    <el-icon><Star /></el-icon>{{ item.avg_rating || '暂无' }}
                  </div>
                </div>
                <div class="title">{{ item.title }}</div>
              </div>
            </el-col>
          </el-row>
        </el-card>

        <!-- 评论区 -->
        <el-card class="section-card">
          <template #header>
            <div class="section-header">
              <span class="section-title">用户评论 ({{ commentTotal }})</span>
            </div>
          </template>
          
          <!-- 发表评论 -->
          <div class="comment-input">
            <el-input
              v-model="commentContent"
              type="textarea"
              :rows="3"
              placeholder="写下你对这部电影的看法..."
              maxlength="500"
              show-word-limit
            />
            <el-button type="primary" @click="submitComment" style="margin-top: 10px">
              发表评论
            </el-button>
          </div>

          <!-- 评论列表 -->
          <div class="comment-list">
            <div v-if="comments.length === 0" class="no-comment">
              暂无评论，快来发表第一条评论吧！
            </div>
            <div v-for="comment in comments" :key="comment.id" class="comment-item">
              <div class="comment-header">
                <div class="comment-user">
                  <el-avatar :size="40">{{ comment.nickname?.charAt(0) || 'U' }}</el-avatar>
                  <span class="nickname">{{ comment.nickname || '匿名用户' }}</span>
                </div>
                <span class="comment-time">{{ comment.create_time }}</span>
              </div>
              <div class="comment-content">{{ comment.content }}</div>
            </div>
          </div>

          <!-- 评论分页 -->
          <el-pagination
            v-if="commentTotal > 10"
            v-model:current-page="commentPage"
            :total="commentTotal"
            :page-size="10"
            layout="prev, pager, next"
            @current-change="getComments"
            style="margin-top: 20px; justify-content: center"
          />
        </el-card>
      </el-main>
    </el-container>

    <!-- 评分弹窗 -->
    <el-dialog v-model="ratingDialogVisible" title="为电影评分" width="500px">
      <div class="rating-dialog">
        <p class="movie-title">{{ movie.title }}</p>
        
        <!-- 手动输入（主要方式） -->
        <div class="rating-input-main">
          <span class="label">请输入评分：</span>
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
          <span class="unit">/ 10 分</span>
        </div>
        
        <!-- 快捷评分按钮 -->
        <div class="quick-ratings">
          <span class="label">或快捷选择：</span>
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
        
        <!-- 评分提示 -->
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

<script setup>
import { ref, onMounted, onUnmounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Star, Film, Edit, ArrowLeft } from '@element-plus/icons-vue'
import request from '../utils/request'

const router = useRouter()
const route = useRoute()

const userInfo = ref({})
const movie = ref({})
const loading = ref(true)
const similarMovies = ref([])

// 评论相关
const comments = ref([])
const commentPage = ref(1)
const commentTotal = ref(0)
const commentContent = ref('')

// 评分弹窗
const ratingDialogVisible = ref(false)
const userRating = ref(0)

// ========================= 方法 =========================
const goBack = () => {
  // 使用 router.push 替代 router.back，避免历史记录问题
  router.push('/home')
}

const handleLogout = () => {
  request.post('/user/logout').finally(() => {
    localStorage.removeItem('userInfo')
    ElMessage.success('已退出登录')
    router.push('/login')
  })
}

const goToMovie = (movieId) => {
  router.push(`/movie/${movieId}`)
}

// 格式化类型
const formatGenres = (genres) => {
  if (!genres) return '未知'
  return genres.split('|').join(' / ')
}

// 格式化演员
const formatActors = (actors) => {
  if (!actors) return '未知'
  return actors.split('|').join('、')
}

// 获取电影详情
const getMovieDetail = async () => {
  const movieId = route.params.id
  if (!movieId) return

  loading.value = true
  try {
    const res = await request.get(`/movie/detail/${movieId}`)
    if (res.code === 200) {
      movie.value = res.data
      // 记录浏览历史
      request.post('/interact/history', {
        movie_id: movieId
      })
    } else {
      ElMessage.error(res.msg)
    }
  } catch (error) {
    ElMessage.error('获取电影详情失败')
  } finally {
    loading.value = false
  }
}

// 获取相似电影
const getSimilarMovies = async () => {
  const movieId = route.params.id
  if (!movieId) return

  try {
    const res = await request.get(`/recommend/similar/${movieId}`, {
      params: { top_n: 6 }
    })
    if (res.code === 200) {
      similarMovies.value = res.data
    }
  } catch (error) {
    console.error('获取相似电影失败', error)
  }
}

// 获取评论列表
const getComments = async () => {
  const movieId = route.params.id
  if (!movieId) return

  try {
    const res = await request.get(`/interact/comments/${movieId}`, {
      params: { page: commentPage.value, page_size: 10 }
    })
    if (res.code === 200) {
      comments.value = res.data.list
      commentTotal.value = res.data.total
    }
  } catch (error) {
    console.error('获取评论失败', error)
  }
}

// 收藏/取消收藏
const toggleFavorite = async () => {
  try {
    const res = await request.post('/interact/favorite/toggle', {
      movie_id: movie.value.movie_id
    })
    if (res.code === 200) {
      movie.value.is_favorite = res.data.is_favorite
      movie.value.favorite_count += res.data.is_favorite ? 1 : -1
      ElMessage.success(res.msg)
    }
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

// 显示评分弹窗
const showRatingDialog = () => {
  userRating.value = movie.value.user_rating || 0
  ratingDialogVisible.value = true
}

// 提交评分
const submitRating = async () => {
  console.log('准备提交评分:', {
    user_id: userInfo.value.user_id,
    movie_id: movie.value.movie_id,
    rating: userRating.value
  })
  
  if (userRating.value <= 0) {
    ElMessage.warning('请选择评分')
    return
  }
  
  if (!userInfo.value.user_id) {
    ElMessage.error('用户未登录')
    return
  }
  
  if (!movie.value.movie_id) {
    ElMessage.error('电影ID不存在')
    return
  }
  
  try {
    const res = await request.post('/interact/rate', {
      movie_id: movie.value.movie_id,
      rating: userRating.value
    })
    console.log('评分响应:', res)
    
    if (res.code === 200) {
      ElMessage.success('评分成功')
      movie.value.user_rating = userRating.value
      ratingDialogVisible.value = false
      getMovieDetail() // 刷新详情
    } else {
      ElMessage.error(res.msg || '评分失败')
    }
  } catch (error) {
    console.error('评分请求失败:', error)
    ElMessage.error('评分失败：' + (error.message || '网络错误'))
  }
}

// 提交评论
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
    ElMessage.error('评论失败')
  }
}

// 监听路由变化
let watchStopHandle = null
watch(() => route.params.id, () => {
  if (route.params.id) {
    getMovieDetail()
    getSimilarMovies()
    getComments()
  }
}, { immediate: false })

// 组件卸载时清理
onUnmounted(() => {
  // 清理可能的异步操作
  if (watchStopHandle) {
    watchStopHandle()
  }
})

// ========================= 初始化 =========================
onMounted(() => {
  const user = localStorage.getItem('userInfo')
  if (!user) {
    ElMessage.error('请先登录')
    router.push('/login')
    return
  }
  userInfo.value = JSON.parse(user)
  
  getMovieDetail()
  getSimilarMovies()
  getComments()
})
</script>

<style scoped>
.header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;
}
.header-left {
  display: flex;
  align-items: center;
  gap: 15px;
}
.header-left h2 { margin: 0; }

.header-right {
  display: flex;
  align-items: center;
  gap: 20px;
}

.nav-buttons {
  display: flex;
  gap: 10px;
}

.nav-buttons .el-button {
  color: #fff;
  border-color: rgba(255, 255, 255, 0.5);
  background: transparent;
}

.nav-buttons .el-button:hover {
  color: #fff;
  border-color: #fff;
  background: rgba(255, 255, 255, 0.1);
}

.main {
  padding: 20px;
  background: #f5f7fa;
  min-height: calc(100vh - 60px);
}

.info-card { margin-bottom: 20px; }

.movie-poster {
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
}
.movie-poster img {
  width: 100%;
  display: block;
}
.no-poster {
  height: 350px;
  background: #f0f0f0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #c0c4cc;
}
.no-poster.small { height: 120px; }

.movie-info { padding-left: 20px; }
.movie-title {
  font-size: 28px;
  margin: 0 0 20px 0;
}

.movie-meta { margin-bottom: 20px; }
.rating-section {
  display: flex;
  align-items: center;
  gap: 30px;
}
.avg-rating {
  display: flex;
  align-items: center;
  gap: 10px;
}
.rating-value {
  font-size: 36px;
  font-weight: bold;
  color: #ff9900;
}
.rating-count {
  color: #909399;
  font-size: 14px;
}
.user-rating {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #606266;
}

.movie-desc { margin-bottom: 20px; }

.action-buttons {
  display: flex;
  gap: 15px;
}

.section-card { margin-bottom: 20px; }
.section-title {
  font-size: 18px;
  font-weight: 600;
}
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.description {
  line-height: 1.8;
  color: #606266;
}

/* 相似电影 */
.similar-movie {
  cursor: pointer;
  transition: transform 0.2s;
}
.similar-movie:hover {
  transform: translateY(-3px);
}
.similar-movie .poster {
  position: relative;
  border-radius: 6px;
  overflow: hidden;
  margin-bottom: 8px;
}
.similar-movie .poster img {
  width: 100%;
  height: 120px;
  object-fit: cover;
  display: block;
}
.similar-movie .rating {
  position: absolute;
  top: 5px;
  right: 5px;
  background: rgba(0, 0, 0, 0.7);
  color: #ffd700;
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 12px;
}
.similar-movie .title {
  font-size: 13px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* 评论区 */
.comment-input {
  margin-bottom: 20px;
  padding-bottom: 20px;
  border-bottom: 1px solid #eee;
}
.comment-list { margin-top: 20px; }
.no-comment {
  text-align: center;
  color: #909399;
  padding: 40px 0;
}
.comment-item {
  padding: 15px 0;
  border-bottom: 1px solid #f0f0f0;
}
.comment-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}
.comment-user {
  display: flex;
  align-items: center;
  gap: 10px;
}
.nickname { font-weight: 500; }
.comment-time {
  color: #909399;
  font-size: 13px;
}
.comment-content {
  color: #606266;
  line-height: 1.6;
  padding-left: 50px;
}

/* 评分弹窗 */
.rating-dialog {
  text-align: center;
  padding: 20px 0;
}
.rating-dialog .movie-title {
  margin-bottom: 30px;
  font-size: 20px;
  font-weight: 600;
  color: #303133;
}

.rating-input-main {
  margin-bottom: 25px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
}
.rating-input-main .label {
  color: #606266;
  font-size: 15px;
  font-weight: 500;
}
.rating-input-main .unit {
  color: #909399;
  font-size: 15px;
}

.quick-ratings {
  margin-bottom: 20px;
}
.quick-ratings .label {
  display: block;
  margin-bottom: 10px;
  color: #606266;
  font-size: 14px;
  text-align: center;
}
.rating-buttons {
  display: flex;
  gap: 8px;
  justify-content: center;
  flex-wrap: wrap;
}

.rating-tips {
  display: flex;
  gap: 8px;
  justify-content: center;
  flex-wrap: wrap;
  margin-top: 15px;
}
</style>
