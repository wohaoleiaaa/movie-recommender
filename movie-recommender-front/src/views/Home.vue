<template>
  <div class="home-page">
    <el-container>
      <!-- 顶部导航栏 -->
      <el-header class="header">
        <div class="header-left">
          <h2>电影推荐系统</h2>
        </div>
        <div class="header-right">
          <el-menu mode="horizontal" :default-active="activeMenu" router class="nav-menu">
            <el-menu-item index="/home">首页</el-menu-item>
            <el-menu-item index="/recommend">推荐</el-menu-item>
            <el-menu-item index="/user-info">我的</el-menu-item>
          </el-menu>
          <div class="user-info">
            <span class="user-name">{{ userInfo.nickname || userInfo.username }}</span>
            <el-button @click="handleLogout" type="danger" size="small">退出</el-button>
          </div>
        </div>
      </el-header>

      <!-- 主内容区 -->
      <el-main class="main" v-loading="loading">
        <!-- 搜索框 -->
        <div class="search-section">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索电影名称..."
            class="search-input"
            @keyup.enter="searchMovies"
            clearable
          >
            <template #append>
              <el-button @click="searchMovies">搜索</el-button>
            </template>
          </el-input>
        </div>

        <!-- 热门电影 -->
        <el-card class="section-card">
          <template #header>
            <div class="section-header">
              <span class="section-title">热门电影</span>
            </div>
          </template>
          <el-row :gutter="20">
            <el-col :span="4" v-for="movie in hotMovies" :key="movie.movie_id">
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
                <div class="movie-title">{{ movie.title }}</div>
                <div class="movie-genres">{{ formatGenres(movie.genres) }}</div>
              </div>
            </el-col>
          </el-row>
        </el-card>

        <!-- 最新电影 -->
        <el-card class="section-card">
          <template #header>
            <div class="section-header">
              <span class="section-title">最新电影</span>
            </div>
          </template>
          <el-row :gutter="20">
            <el-col :span="4" v-for="movie in newMovies" :key="movie.movie_id">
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
                <div class="movie-title">{{ movie.title }}</div>
                <div class="movie-genres">{{ formatGenres(movie.genres) }}</div>
              </div>
            </el-col>
          </el-row>
        </el-card>

        <!-- 搜索结果 -->
        <el-card class="section-card" v-if="searchResults.length > 0">
          <template #header>
            <div class="section-header">
              <span class="section-title">搜索结果 ({{ searchResults.length }})</span>
            </div>
          </template>
          <el-row :gutter="20">
            <el-col :span="4" v-for="movie in searchResults" :key="movie.movie_id">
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
                <div class="movie-title">{{ movie.title }}</div>
                <div class="movie-genres">{{ formatGenres(movie.genres) }}</div>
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
import { Star, Film } from '@element-plus/icons-vue'
import request from '../utils/request'

const router = useRouter()
const userInfo = ref({})
const loading = ref(true)
const activeMenu = ref('/home')
const searchKeyword = ref('')

// 电影数据
const hotMovies = ref([])
const newMovies = ref([])
const searchResults = ref([])

// ========================= 方法 =========================
const goToMovie = (movieId) => {
  router.push(`/movie/${movieId}`)
}

// 格式化类型
const formatGenres = (genres) => {
  if (!genres) return '未知'
  return genres.split('|').join(' / ')
}

// 获取热门电影
const getHotMovies = async () => {
  try {
    const res = await request.get('/recommend/hot', {
      params: { top_n: 12 }
    })
    if (res.code === 200) {
      hotMovies.value = res.data
    }
  } catch (error) {
    console.error('获取热门电影失败', error)
  }
}

// 获取最新电影
const getNewMovies = async () => {
  try {
    const res = await request.get('/movie/list', {
      params: { page: 1, page_size: 12 }
    })
    if (res.code === 200) {
      newMovies.value = res.data.list
    }
  } catch (error) {
    console.error('获取最新电影失败', error)
  }
}

// 搜索电影
const searchMovies = async () => {
  if (!searchKeyword.value.trim()) {
    searchResults.value = []
    return
  }

  try {
    const res = await request.get('/movie/list', {
      params: { keyword: searchKeyword.value, page: 1, page_size: 50 }
    })
    if (res.code === 200) {
      searchResults.value = res.data.list
    }
  } catch (error) {
    console.error('搜索电影失败', error)
  }
}

// 退出登录
const handleLogout = () => {
  localStorage.removeItem('userInfo')
  ElMessage.success('退出成功')
  router.push('/login')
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

  loading.value = true
  Promise.all([
    getHotMovies(),
    getNewMovies()
  ]).finally(() => {
    loading.value = false
  })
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

.header-left h2 {
  margin: 0;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 20px;
}

.nav-menu {
  background: transparent;
  border-bottom: none;
}

.nav-menu .el-menu-item {
  color: #fff;
}

.nav-menu .el-menu-item.is-active {
  background-color: rgba(255, 255, 255, 0.2);
  border-bottom: 2px solid #fff;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.user-name {
  font-size: 14px;
}

.main {
  padding: 20px;
  background: #f5f7fa;
  min-height: calc(100vh - 60px);
}

.search-section {
  margin-bottom: 20px;
  display: flex;
  justify-content: center;
}

.search-input {
  width: 500px;
}

.section-card {
  margin-bottom: 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.section-title {
  font-size: 18px;
  font-weight: 600;
}

.movie-card {
  cursor: pointer;
  transition: transform 0.2s;
  margin-bottom: 20px;
}

.movie-card:hover {
  transform: translateY(-5px);
}

.movie-poster {
  position: relative;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
}

.movie-poster img {
  width: 100%;
  height: 200px;
  object-fit: cover;
  display: block;
}

.no-poster {
  height: 200px;
  background: #f0f0f0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #c0c4cc;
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

.movie-title {
  font-size: 14px;
  font-weight: 500;
  margin-top: 8px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.movie-genres {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>