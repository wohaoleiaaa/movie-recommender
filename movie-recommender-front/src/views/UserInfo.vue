<template>
  <div class="user-info-page">
    <el-container>
      <!-- 顶部导航栏 -->
      <el-header class="header">
        <div class="header-left">
          <h2>电影推荐系统</h2>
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
        <el-row :gutter="20">
          <!-- 左侧：用户信息卡片 -->
          <el-col :span="8">
            <el-card class="user-card">
              <div class="user-avatar">
                <el-avatar :size="100">{{ userInfo.nickname?.charAt(0) || 'U' }}</el-avatar>
              </div>
              <h3 class="user-name-large">{{ userInfo.nickname || userInfo.username }}</h3>
              <el-descriptions :column="1" border class="user-desc">
                <el-descriptions-item label="用户名">{{ userInfo.username }}</el-descriptions-item>
                <el-descriptions-item label="昵称">{{ userInfo.nickname || '未设置' }}</el-descriptions-item>
                <el-descriptions-item label="邮箱">{{ userInfo.email || '未设置' }}</el-descriptions-item>
                <el-descriptions-item label="注册时间">{{ formatTime(userInfo.create_time) }}</el-descriptions-item>
              </el-descriptions>

              <el-button type="primary" @click="showEditDialog" style="width: 100%; margin-top: 20px">
                编辑资料
              </el-button>
            </el-card>

            <!-- 统计信息 -->
            <el-card class="stats-card">
              <template #header><span class="section-title">数据统计</span></template>
              <div class="stats-grid">
                <div class="stat-item">
                  <div class="stat-value">{{ stats.rating_count || 0 }}</div>
                  <div class="stat-label">评分数</div>
                </div>
                <div class="stat-item">
                  <div class="stat-value">{{ stats.favorite_count || 0 }}</div>
                  <div class="stat-label">收藏数</div>
                </div>
                <div class="stat-item">
                  <div class="stat-value">{{ stats.comment_count || 0 }}</div>
                  <div class="stat-label">评论数</div>
                </div>
                <div class="stat-item">
                  <div class="stat-value">{{ stats.history_count || 0 }}</div>
                  <div class="stat-label">浏览数</div>
                </div>
              </div>
            </el-card>
          </el-col>

          <!-- 右侧：Tab 内容 -->
          <el-col :span="16">
            <el-tabs v-model="activeTab" @tab-change="handleTabChange" class="content-tabs">
              <!-- 我的评分 -->
              <el-tab-pane label="我的评分" name="ratings">
                <div v-if="ratings.length === 0" class="no-data">
                  <el-empty description="暂无评分记录" />
                </div>
                <div v-else class="movie-list">
                  <div v-for="item in ratings" :key="item.movie_id" class="movie-item" @click="goToMovie(item.movie_id)">
                    <div class="movie-poster">
                      <img v-if="item.poster_url" :src="item.poster_url" :alt="item.title" />
                      <div v-else class="no-poster small">
                        <el-icon size="30"><Film /></el-icon>
                      </div>
                    </div>
                    <div class="movie-info">
                      <div class="movie-title">{{ item.title }}</div>
                      <div class="movie-genres">{{ formatGenres(item.genres) }}</div>
                      <div class="rating-info">
                        <span>我的评分：</span>
                        <el-rate :model-value="item.rating" disabled />
                        <span class="rating-value">{{ item.rating }}</span>
                      </div>
                      <div class="rating-time">评分时间：{{ formatTime(item.rating_time) }}</div>
                    </div>
                  </div>
                </div>
                <el-pagination
                  v-if="ratingTotal > 10"
                  v-model:current-page="ratingPage"
                  :total="ratingTotal"
                  :page-size="10"
                  layout="prev, pager, next"
                  @current-change="getRatings"
                  style="margin-top: 20px; justify-content: center"
                />
              </el-tab-pane>

              <!-- 我的收藏 -->
              <el-tab-pane label="我的收藏" name="favorites">
                <div v-if="favorites.length === 0" class="no-data">
                  <el-empty description="暂无收藏" />
                </div>
                <el-row :gutter="20" v-else>
                  <el-col :span="6" v-for="movie in favorites" :key="movie.movie_id">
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
                <el-pagination
                  v-if="favoriteTotal > 8"
                  v-model:current-page="favoritePage"
                  :total="favoriteTotal"
                  :page-size="8"
                  layout="prev, pager, next"
                  @current-change="getFavorites"
                  style="margin-top: 20px; justify-content: center"
                />
              </el-tab-pane>

              <!-- 浏览历史 -->
              <el-tab-pane label="浏览历史" name="history">
                <div v-if="histories.length === 0" class="no-data">
                  <el-empty description="暂无浏览记录" />
                </div>
                <div v-else class="movie-list">
                  <div v-for="item in histories" :key="item.movie_id" class="movie-item" @click="goToMovie(item.movie_id)">
                    <div class="movie-poster">
                      <img v-if="item.poster_url" :src="item.poster_url" :alt="item.title" />
                      <div v-else class="no-poster small">
                        <el-icon size="30"><Film /></el-icon>
                      </div>
                    </div>
                    <div class="movie-info">
                      <div class="movie-title">{{ item.title }}</div>
                      <div class="movie-genres">{{ formatGenres(item.genres) }}</div>
                      <div class="view-time">浏览时间：{{ formatTime(item.last_view_time) }}</div>
                    </div>
                  </div>
                </div>
                <el-pagination
                  v-if="historyTotal > 10"
                  v-model:current-page="historyPage"
                  :total="historyTotal"
                  :page-size="10"
                  layout="prev, pager, next"
                  @current-change="getHistories"
                  style="margin-top: 20px; justify-content: center"
                />
              </el-tab-pane>
            </el-tabs>
          </el-col>
        </el-row>
      </el-main>
    </el-container>

    <!-- 编辑资料弹窗 -->
    <el-dialog v-model="editDialogVisible" title="编辑资料" width="500px">
      <el-form :model="editForm" label-width="80px">
        <el-form-item label="昵称">
          <el-input v-model="editForm.nickname" placeholder="请输入昵称" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="editForm.email" placeholder="请输入邮箱" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitEdit">保存</el-button>
      </template>
    </el-dialog>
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
const activeMenu = ref('/user-info')
const activeTab = ref('ratings')

// 统计数据
const stats = ref({})

// 评分相关
const ratings = ref([])
const ratingPage = ref(1)
const ratingTotal = ref(0)

// 收藏相关
const favorites = ref([])
const favoritePage = ref(1)
const favoriteTotal = ref(0)

// 浏览历史相关
const histories = ref([])
const historyPage = ref(1)
const historyTotal = ref(0)

// 编辑资料
const editDialogVisible = ref(false)
const editForm = ref({
  nickname: '',
  email: ''
})

// ========================= 方法 =========================
const goToMovie = (movieId) => {
  router.push(`/movie/${movieId}`)
}

// 格式化类型
const formatGenres = (genres) => {
  if (!genres) return '未知'
  return genres.split('|').join(' / ')
}

// 格式化时间
const formatTime = (time) => {
  if (!time) return '未知'
  return time
}

// 获取统计数据
const getStats = async () => {
  try {
    const res = await request.get('/user/stats', {
      params: { user_id: userInfo.value.user_id }
    })
    if (res.code === 200) {
      stats.value = res.data
    }
  } catch (error) {
    console.error('获取统计数据失败', error)
  }
}

// 获取评分记录
const getRatings = async () => {
  try {
    const res = await request.get('/interact/ratings', {
      params: {
        user_id: userInfo.value.user_id,
        page: ratingPage.value,
        page_size: 10
      }
    })
    if (res.code === 200) {
      ratings.value = res.data.list
      ratingTotal.value = res.data.total
    }
  } catch (error) {
    console.error('获取评分记录失败', error)
  }
}

// 获取收藏列表
const getFavorites = async () => {
  try {
    const res = await request.get('/interact/favorites', {
      params: {
        user_id: userInfo.value.user_id,
        page: favoritePage.value,
        page_size: 8
      }
    })
    console.log('收藏列表API响应:', res)
    if (res.code === 200) {
      favorites.value = res.data.list
      favoriteTotal.value = res.data.total
    } else {
      ElMessage.error(res.msg || '获取收藏失败')
    }
  } catch (error) {
    console.error('获取收藏列表失败', error)
    ElMessage.error('获取收藏列表失败，请检查网络或后端服务')
  }
}

// 获取浏览历史
const getHistories = async () => {
  try {
    const res = await request.get('/interact/history', {
      params: {
        user_id: userInfo.value.user_id,
        page: historyPage.value,
        page_size: 10
      }
    })
    console.log('浏览历史API响应:', res)
    if (res.code === 200) {
      histories.value = res.data.list
      historyTotal.value = res.data.total
    } else {
      ElMessage.error(res.msg || '获取浏览历史失败')
    }
  } catch (error) {
    console.error('获取浏览历史失败', error)
    ElMessage.error('获取浏览历史失败，请检查网络或后端服务')
  }
}

// 显示编辑弹窗
const showEditDialog = () => {
  editForm.value = {
    nickname: userInfo.value.nickname || '',
    email: userInfo.value.email || ''
  }
  editDialogVisible.value = true
}

// 提交编辑
const submitEdit = async () => {
  try {
    const res = await request.post('/user/update-nickname', {
      user_id: userInfo.value.user_id,
      nickname: editForm.value.nickname
    })
    if (res.code === 200) {
      ElMessage.success('更新成功')
      editDialogVisible.value = false
      // 更新本地存储
      const updatedUser = { ...userInfo.value, nickname: editForm.value.nickname }
      localStorage.setItem('userInfo', JSON.stringify(updatedUser))
      userInfo.value = updatedUser
    } else {
      ElMessage.error(res.msg)
    }
  } catch (error) {
    ElMessage.error('更新失败')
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
    getStats(),
    getRatings()
  ]).finally(() => {
    loading.value = false
  })
  
  // 延迟加载其他标签页数据（当用户切换时加载）
  // 这样可以让初始加载更快
})

// 监听标签页切换
const handleTabChange = (paneName) => {
  console.log('切换标签页:', paneName)
  switch (paneName) {
    case 'favorites':
      if (favorites.value.length === 0) {
        getFavorites()
      }
      break
    case 'history':
      if (histories.value.length === 0) {
        getHistories()
      }
      break
  }
}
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

.user-card {
  text-align: center;
  margin-bottom: 20px;
}

.user-avatar {
  margin-bottom: 15px;
}

.user-name-large {
  margin-bottom: 20px;
  font-size: 24px;
}

.user-desc {
  margin-top: 20px;
}

.stats-card {
  margin-bottom: 20px;
}

.section-title {
  font-size: 18px;
  font-weight: 600;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 15px;
}

.stat-item {
  text-align: center;
  padding: 15px;
  background: #f5f7fa;
  border-radius: 8px;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #667eea;
  margin-bottom: 5px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
}

.content-tabs {
  background: #fff;
  padding: 0 20px;
  border-radius: 8px;
}

.no-data {
  padding: 40px 0;
}

.movie-list {
  margin-top: 15px;
}

.movie-item {
  display: flex;
  gap: 15px;
  padding: 15px;
  border-bottom: 1px solid #f0f0f0;
  cursor: pointer;
  transition: background 0.2s;
}

.movie-item:hover {
  background: #f5f7fa;
}

.movie-item .movie-poster {
  flex-shrink: 0;
}

.movie-item .movie-poster img {
  width: 80px;
  height: 120px;
  object-fit: cover;
  border-radius: 6px;
  display: block;
}

.movie-item .no-poster.small {
  width: 80px;
  height: 120px;
  background: #f0f0f0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #c0c4cc;
  border-radius: 6px;
}

.movie-item .movie-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.movie-item .movie-title {
  font-size: 16px;
  font-weight: 500;
  margin-bottom: 8px;
}

.movie-item .movie-genres {
  font-size: 13px;
  color: #909399;
  margin-bottom: 8px;
}

.rating-info {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 5px;
}

.rating-value {
  font-weight: bold;
  color: #ff9900;
}

.rating-time,
.view-time {
  font-size: 12px;
  color: #c0c4cc;
}

.movie-card {
  cursor: pointer;
  transition: transform 0.2s;
  margin-bottom: 20px;
}

.movie-card:hover {
  transform: translateY(-5px);
}

.movie-card .movie-poster {
  position: relative;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
}

.movie-card .movie-poster img {
  width: 100%;
  height: 200px;
  object-fit: cover;
  display: block;
}

.movie-card .no-poster {
  height: 200px;
  background: #f0f0f0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #c0c4cc;
}

.movie-card .movie-rating {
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

.movie-card .movie-title {
  font-size: 14px;
  font-weight: 500;
  margin-top: 8px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.movie-card .movie-genres {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>