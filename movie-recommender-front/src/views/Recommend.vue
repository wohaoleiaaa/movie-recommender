<template>
  <div class="recommend-container">
    <el-container>
      <!-- 顶部导航 -->
      <el-header class="header">
        <div class="header-left">
          <el-button @click="goBack" type="text" style="color: #fff">
            <el-icon><ArrowLeft /></el-icon> 返回首页
          </el-button>
          <h2>个性化推荐</h2>
        </div>
        <div class="header-right">
          <span class="user-name">{{ userInfo.nickname || userInfo.username }}</span>
        </div>
      </el-header>

      <el-main class="main" v-loading="loading">
        <!-- 冷启动提示 -->
        <el-alert
          v-if="isColdStart"
          title="温馨提示"
          type="info"
          :closable="false"
          show-icon
          class="cold-start-alert"
        >
          <template #default>
            您目前评分较少，系统为您推荐热门电影。多给电影评分可以获得更精准的个性化推荐哦！
          </template>
        </el-alert>

        <!-- 混合推荐结果 -->
        <el-card class="section-card">
          <template #header>
            <div class="section-header">
              <span class="section-title">
                <el-icon><Star /></el-icon>
                {{ isColdStart ? '热门推荐' : '为你精选' }}
              </span>
              <el-button type="primary" size="small" @click="refreshRecommend">
                <el-icon><Refresh /></el-icon> 换一批
              </el-button>
            </div>
          </template>
          <el-row :gutter="20">
            <el-col :span="4" v-for="movie in recommendList" :key="movie.movie_id">
              <div class="movie-card" @click="goToMovie(movie.movie_id)">
                <div class="movie-poster">
                  <img v-if="movie.poster_url" :src="movie.poster_url" :alt="movie.title" />
                  <div v-else class="no-poster">
                    <el-icon size="40"><Film /></el-icon>
                  </div>
                  <div class="movie-rating">
                    <el-icon><Star /></el-icon>
                    {{ movie.avg_rating || '暂无' }}
                  </div>
                </div>
                <div class="movie-info">
                  <div class="movie-title" :title="movie.title">{{ movie.title }}</div>
                  <div class="movie-genre">{{ formatGenres(movie.genres) }}</div>
                </div>
              </div>
            </el-col>
          </el-row>
        </el-card>

        <!-- 按类型推荐 -->
        <el-card class="section-card">
          <template #header>
            <div class="section-header">
              <span class="section-title">
                <el-icon><Collection /></el-icon>
                按类型探索
              </span>
              <el-select
                v-model="selectedGenre"
                placeholder="选择类型"
                @change="getGenreRecommend"
                style="width: 150px"
              >
                <el-option
                  v-for="genre in genreList"
                  :key="genre"
                  :label="genre"
                  :value="genre"
                />
              </el-select>
            </div>
          </template>
          <el-row :gutter="20" v-if="genreMovies.length > 0">
            <el-col :span="4" v-for="movie in genreMovies" :key="movie.movie_id">
              <div class="movie-card" @click="goToMovie(movie.movie_id)">
                <div class="movie-poster">
                  <img v-if="movie.poster_url" :src="movie.poster_url" :alt="movie.title" />
                  <div v-else class="no-poster">
                    <el-icon size="40"><Film /></el-icon>
                  </div>
                  <div class="movie-rating">
                    <el-icon><Star /></el-icon>
                    {{ movie.avg_rating || '暂无' }}
                  </div>
                </div>
                <div class="movie-info">
                  <div class="movie-title" :title="movie.title">{{ movie.title }}</div>
                  <div class="movie-genre">{{ formatGenres(movie.genres) }}</div>
                </div>
              </div>
            </el-col>
          </el-row>
          <el-empty v-else description="请选择一个类型查看推荐" />
        </el-card>

        <!-- 热门榜单 -->
        <el-card class="section-card">
          <template #header>
            <span class="section-title">
              <el-icon><TrendCharts /></el-icon>
              热门榜单
            </span>
          </template>
          <el-row :gutter="20">
            <el-col :span="12">
              <div class="rank-list">
                <div
                  v-for="(movie, index) in hotMovies.slice(0, 5)"
                  :key="movie.movie_id"
                  class="rank-item"
                  @click="goToMovie(movie.movie_id)"
                >
                  <span :class="['rank-num', { top3: index < 3 }]">{{ index + 1 }}</span>
                  <div class="rank-info">
                    <div class="rank-title">{{ movie.title }}</div>
                    <div class="rank-meta">
                      <el-icon><Star /></el-icon>
                      {{ movie.avg_rating || '暂无' }}
                      <span class="rating-count">{{ movie.rating_count || 0 }}人评分</span>
                    </div>
                  </div>
                </div>
              </div>
            </el-col>
            <el-col :span="12">
              <div class="rank-list">
                <div
                  v-for="(movie, index) in hotMovies.slice(5, 10)"
                  :key="movie.movie_id"
                  class="rank-item"
                  @click="goToMovie(movie.movie_id)"
                >
                  <span class="rank-num">{{ index + 6 }}</span>
                  <div class="rank-info">
                    <div class="rank-title">{{ movie.title }}</div>
                    <div class="rank-meta">
                      <el-icon><Star /></el-icon>
                      {{ movie.avg_rating || '暂无' }}
                      <span class="rating-count">{{ movie.rating_count || 0 }}人评分</span>
                    </div>
                  </div>
                </div>
              </div>
            </el-col>
          </el-row>
        </el-card>
      </el-main>
    </el-container>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Star, Film, ArrowLeft, Refresh, Collection, TrendCharts } from '@element-plus/icons-vue'
import request from '../utils/request'

const router = useRouter()

const userInfo = ref({})
const loading = ref(true)
const isColdStart = ref(false)
const recommendList = ref([])
const hotMovies = ref([])
const genreList = ref([])
const selectedGenre = ref('')
const genreMovies = ref([])

// ========================= 方法 =========================
const goBack = () => router.push('/home')
const goToMovie = (movieId) => router.push(`/movie/${movieId}`)

const formatGenres = (genres) => {
  if (!genres) return '未知'
  return genres.split('|').slice(0, 2).join(' / ')
}

// 获取个性化推荐
const getRecommend = async () => {
  loading.value = true
  try {
    const res = await request.get('/recommend/hybrid', {
      params: { user_id: userInfo.value.user_id, top_n: 12 }
    })
    if (res.code === 200) {
      recommendList.value = res.data
      isColdStart.value = res.is_cold_start || false
    }
  } catch (error) {
    ElMessage.error('获取推荐结果失败')
  } finally {
    loading.value = false
  }
}

// 刷新推荐
const refreshRecommend = () => {
  getRecommend()
  ElMessage.success('已为您刷新推荐')
}

// 获取热门电影
const getHotMovies = async () => {
  try {
    const res = await request.get('/recommend/hot', { params: { top_n: 10 } })
    if (res.code === 200) {
      hotMovies.value = res.data
    }
  } catch (error) {
    console.error('获取热门电影失败', error)
  }
}

// 获取类型列表
const getGenreList = async () => {
  try {
    const res = await request.get('/movie/genres')
    if (res.code === 200) {
      genreList.value = res.data
      // 默认选中第一个类型
      if (res.data.length > 0) {
        selectedGenre.value = res.data[0]
        getGenreRecommend()
      }
    }
  } catch (error) {
    console.error('获取类型列表失败', error)
  }
}

// 按类型获取推荐
const getGenreRecommend = async () => {
  if (!selectedGenre.value) return
  try {
    const res = await request.get('/recommend/by-genre', {
      params: { genre: selectedGenre.value, top_n: 6 }
    })
    if (res.code === 200) {
      genreMovies.value = res.data
    }
  } catch (error) {
    console.error('获取类型推荐失败', error)
  }
}

// ========================= 初始化 =========================
onMounted(() => {
  const user = localStorage.getItem('userInfo')
  if (!user) {
    ElMessage.error('请先登录')
    router.push('/login')
    return
  }
  userInfo.value = JSON.parse(user)
  
  getRecommend()
  getHotMovies()
  getGenreList()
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

.main {
  padding: 20px;
  background: #f5f7fa;
  min-height: calc(100vh - 60px);
}

.cold-start-alert {
  margin-bottom: 20px;
}

.section-card { margin-bottom: 20px; }
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.section-title {
  font-size: 18px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 电影卡片 */
.movie-card {
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}
.movie-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.15);
}
.movie-poster {
  position: relative;
  height: 180px;
  background: #f0f0f0;
  display: flex;
  align-items: center;
  justify-content: center;
}
.movie-poster img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.no-poster {
  color: #c0c4cc;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
}
.movie-rating {
  position: absolute;
  top: 8px;
  right: 8px;
  background: rgba(0, 0, 0, 0.7);
  color: #ffd700;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 12px;
  display: flex;
  align-items: center;
  gap: 4px;
}
.movie-info {
  padding: 12px;
}
.movie-title {
  font-size: 14px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-bottom: 6px;
}
.movie-genre {
  font-size: 12px;
  color: #909399;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* 排行榜 */
.rank-list {
  padding: 0 10px;
}
.rank-item {
  display: flex;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid #f0f0f0;
  cursor: pointer;
  transition: background 0.2s;
}
.rank-item:hover {
  background: #f9f9f9;
}
.rank-item:last-child {
  border-bottom: none;
}
.rank-num {
  width: 30px;
  height: 30px;
  border-radius: 6px;
  background: #f0f0f0;
  color: #909399;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  margin-right: 15px;
}
.rank-num.top3 {
  background: linear-gradient(135deg, #ff9500 0%, #ff5e3a 100%);
  color: #fff;
}
.rank-info {
  flex: 1;
  overflow: hidden;
}
.rank-title {
  font-size: 14px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-bottom: 4px;
}
.rank-meta {
  font-size: 12px;
  color: #ff9900;
  display: flex;
  align-items: center;
  gap: 4px;
}
.rating-count {
  color: #909399;
  margin-left: 8px;
}
</style>
