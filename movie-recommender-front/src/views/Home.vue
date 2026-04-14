<template>
  <div class="home-page">
    <el-container>
      <!-- 顶部导航栏 -->
      <el-header class="header">
        <div class="header-left">
          <h2>电影推荐系统</h2>
        </div>
        <div class="header-right">
          <div class="nav-buttons">
            <el-button 
              :type="activeMenu === '/home' ? 'primary' : 'default'" 
              @click="router.push('/home')"
              plain
            >
              首页
            </el-button>
            <el-button 
              :type="activeMenu === '/recommend' ? 'primary' : 'default'" 
              @click="router.push('/recommend')"
              plain
            >
              推荐
            </el-button>
            <el-button 
              :type="activeMenu === '/user-info' ? 'primary' : 'default'" 
              @click="router.push('/user-info')"
              plain
            >
              我的
            </el-button>
            <el-button 
              v-if="userInfo.role === 1"
              :type="activeMenu === '/admin' ? 'warning' : 'default'" 
              @click="router.push('/admin')"
              plain
            >
              管理后台
            </el-button>
          </div>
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
            @keyup.enter="handleSearchEnter"
            @clear="handleClearSearch"
            clearable
          >
            <template #append>
              <el-button @click="handleSearchButtonClick">搜索</el-button>
            </template>
          </el-input>
        </div>

        <!-- 搜索结果（点击搜索按钮后显示） -->
        <el-card class="section-card" v-if="searchHasSearched">
          <template #header>
            <div class="section-header">
              <span class="section-title">搜索结果 (共 {{ searchTotal }} 部)</span>
              <el-button @click="handleClearSearch" type="text" size="small">清空搜索</el-button>
            </div>
          </template>
          
          <!-- 有搜索结果 -->
          <el-row :gutter="20" v-if="searchResults.length > 0">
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
          
          <!-- 分页 -->
          <div class="pagination-container" v-if="searchTotal > searchPageSize">
            <el-pagination
              v-model:current-page="searchPage"
              :page-size="searchPageSize"
              :total="searchTotal"
              layout="prev, pager, next"
              @current-change="handleSearchPageChange"
            />
          </div>
          
          <!-- 搜索无结果 -->
          <div v-if="searchResults.length === 0" class="no-results">
            <el-icon size="60" color="#c0c4cc"><Search /></el-icon>
            <p>未找到与 "{{ searchKeyword }}" 相关的电影</p>
            <el-button @click="handleClearSearch" type="primary">重新搜索</el-button>
          </div>
        </el-card>

        <!-- 热门电影（未搜索时显示） -->
        <el-card class="section-card" v-if="!searchHasSearched">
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

        <!-- 最新电影（未搜索时显示） -->
        <el-card class="section-card" v-if="!searchHasSearched">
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
      </el-main>
    </el-container>
  </div>
</template>

<script>
export default {
  name: 'HomeView'
}
</script>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Star, Film, Search } from '@element-plus/icons-vue'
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
const searchTotal = ref(0)
const searchPage = ref(1)
const searchPageSize = 24 // 每页显示24部电影（4行 x 6列）
const searchHasSearched = ref(false) // 标记是否已经执行过搜索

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
const searchMovies = async (page = 1) => {
  console.log('开始搜索，关键词:', searchKeyword.value, '页码:', page)
  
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
        keyword: searchKeyword.value, 
        page: page, 
        page_size: searchPageSize 
      }
    })
    console.log('搜索结果:', res)
    if (res.code === 200) {
      searchResults.value = res.data.list || []
      searchTotal.value = res.data.total || 0
      if (searchResults.value.length === 0 && page === 1) {
        ElMessage.info('未找到相关电影')
      }
    } else {
      ElMessage.error(res.msg || '搜索失败')
      searchResults.value = []
      searchTotal.value = 0
    }
  } catch (error) {
    console.error('搜索电影失败', error)
    ElMessage.error('搜索失败，请稍后重试')
    searchResults.value = []
    searchTotal.value = 0
  } finally {
    loading.value = false
  }
}

// 处理回车键搜索
const handleSearchEnter = () => {
  searchMovies(1)
}

// 处理搜索按钮点击
const handleSearchButtonClick = () => {
  searchMovies(1)
}

// 搜索分页切换
const handleSearchPageChange = (page) => {
  searchMovies(page)
  // 滚动到顶部
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

// 清空搜索
const handleClearSearch = () => {
  searchKeyword.value = ''
  searchResults.value = []
  searchTotal.value = 0
  searchPage.value = 1
  searchHasSearched.value = false
}

// 退出登录
const handleLogout = () => {
  request.post('/user/logout').finally(() => {
    localStorage.removeItem('userInfo')
    ElMessage.success('退出成功')
    router.push('/login')
  })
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
  
  // 调试：打印用户信息
  console.log('当前用户信息:', userInfo.value)
  console.log('用户角色 (role):', userInfo.value.role)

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

.nav-buttons .el-button--primary {
  color: #fff;
  border-color: #fff;
  background: rgba(255, 255, 255, 0.2);
}

.nav-buttons .el-button--warning {
  color: #fff;
  border-color: #ffd700;
  background: rgba(255, 215, 0, 0.2);
}

.nav-menu {
  background: transparent;
  border-bottom: none;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.nav-menu .el-menu-item {
  color: #fff;
}

.nav-menu .el-menu-item.is-active {
  background-color: rgba(255, 255, 255, 0.2);
  border-bottom: 2px solid #fff;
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

.no-results {
  text-align: center;
  padding: 60px 20px;
}

.no-results p {
  margin: 20px 0;
  font-size: 16px;
  color: #909399;
}

.pagination-container {
  display: flex;
  justify-content: center;
  margin-top: 30px;
  padding: 20px 0;
}
</style>
