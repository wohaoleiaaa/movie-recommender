<template>
  <div class="recommend-page">
    <el-container>
      <!-- 顶部导航栏 -->
      <el-header class="header">
        <div class="header-left">
          <h2>电影推荐系统</h2>
        </div>
        <div class="header-right">
          <div class="nav-buttons">
            <el-button 
              :type="activeMenu === '/home' ? 'default' : 'default'" 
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
              :type="activeMenu === '/user-info' ? 'default' : 'default'" 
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
        <!-- 推荐类型切换 -->
        <el-tabs v-model="activeTab" @tab-change="handleTabChange" class="recommend-tabs">
          <el-tab-pane label="基于内容的推荐" name="content">
            <template #label>
              <span>基于内容的推荐</span>
            </template>
          </el-tab-pane>
          <el-tab-pane label="协同过滤推荐" name="collaborative">
            <template #label>
              <span>协同过滤推荐</span>
            </template>
          </el-tab-pane>
          <el-tab-pane label="SVD推荐" name="svd">
            <template #label>
              <span>SVD推荐</span>
            </template>
          </el-tab-pane>
          <el-tab-pane label="混合推荐" name="hybrid">
            <template #label>
              <span>混合推荐</span>
            </template>
          </el-tab-pane>
        </el-tabs>

        <!-- 算法说明 -->
        <el-alert
          :title="algorithmDescription.title"
          :description="algorithmDescription.desc"
          type="info"
          :closable="false"
          show-icon
          style="margin-bottom: 20px"
        />

        <!-- 推荐电影列表 -->
        <el-card class="section-card">
          <template #header>
            <div class="section-header">
              <span class="section-title">{{ tabTitle }}</span>
              <el-button @click="refreshRecommend" type="primary" :loading="loading">
                <el-icon><Refresh /></el-icon> 换一批
              </el-button>
            </div>
          </template>

          <div v-if="recommendMovies.length === 0" class="no-data">
            <el-empty :description="emptyDescription">
              <el-button type="primary" @click="goToHome">去首页找电影评分</el-button>
            </el-empty>
          </div>

          <el-row :gutter="20" v-else>
            <el-col :span="4" v-for="movie in recommendMovies" :key="movie.movie_id">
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
                  <div class="movie-score" v-if="movie.predict_score">
                    预测: {{ movie.predict_score.toFixed(1) }}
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
  name: 'RecommendView'
}
</script>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Star, Film, Refresh } from '@element-plus/icons-vue'
import request from '../utils/request'

const router = useRouter()
const userInfo = ref({})
const loading = ref(true)
const activeMenu = ref('/recommend')
const activeTab = ref('content')
const recommendMovies = ref([])

// 计算标签标题
const tabTitle = computed(() => {
  const titles = {
    content: '基于内容的推荐',
    collaborative: '协同过滤推荐',
    svd: 'SVD推荐',
    hybrid: '混合推荐'
  }
  return titles[activeTab.value] || '推荐电影'
})

// 算法说明
const algorithmDescription = computed(() => {
  const descriptions = {
    content: {
      title: '📊 基于内容的推荐',
      desc: '根据您评分较高的电影，推荐与您喜好类型相似的电影。例如您喜欢科幻片，系统会推荐更多科幻类型的电影。'
    },
    collaborative: {
      title: '👥 协同过滤推荐',
      desc: '通过分析与您评分相似的其他用户的喜好，推荐他们喜欢但您还没看过的电影。"和你品味相似的人也喜欢这个"。'
    },
    svd: {
      title: '🧮 SVD矩阵分解推荐',
      desc: '利用奇异值分解技术，从海量评分数据中挖掘潜在的电影特征和用户偏好，预测您可能会对哪些电影给出高分。'
    },
    hybrid: {
      title: '🌟 混合推荐',
      desc: '综合以上三种推荐算法的结果，取交集或加权融合，为您提供最全面、最精准的个性化推荐。'
    }
  }
  return descriptions[activeTab.value] || { title: '推荐算法', desc: '' }
})

// 空数据提示
const emptyDescription = computed(() => {
  if (recommendMovies.value.length === 0) {
    return '暂无推荐数据，请先去首页浏览电影并评分，系统会根据您的喜好进行推荐'
  }
  return '暂无数据'
})

// ========================= 方法 =========================
const goToMovie = (movieId) => {
  router.push(`/movie/${movieId}`)
}

const goToHome = () => {
  router.push('/home')
}

// 格式化类型
const formatGenres = (genres) => {
  if (!genres) return '未知'
  return genres.split('|').join(' / ')
}

// Tab 切换
const handleTabChange = (paneName) => {
  console.log('切换推荐类型:', paneName)
  activeTab.value = paneName
  getRecommendations()
}

// 获取推荐电影
const getRecommendations = async () => {
  if (!userInfo.value.user_id) return

  console.log('获取推荐，类型:', activeTab.value, '用户ID:', userInfo.value.user_id)
  loading.value = true
  try {
    let res
    const params = {
      top_n: 24  // 获取24个候选，前端随机选12个
    }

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
      case 'hybrid':
        res = await request.get('/recommend/hybrid', { params })
        break
      default:
        res = await request.get('/recommend/hybrid', { params })
    }

    console.log('推荐API响应:', res)
    if (res.code === 200) {
      const allMovies = res.data || []
      // 随机选取12个电影
      if (allMovies.length > 12) {
        const shuffled = [...allMovies].sort(() => Math.random() - 0.5)
        recommendMovies.value = shuffled.slice(0, 12)
      } else {
        recommendMovies.value = allMovies
      }
      if (recommendMovies.value.length === 0) {
        ElMessage.info('暂无推荐数据，可能是因为您的评分数据不足')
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

// 刷新推荐
const refreshRecommend = () => {
  getRecommendations()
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

  getRecommendations()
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

.recommend-tabs {
  margin-bottom: 20px;
  background: #fff;
  padding: 0 20px;
  border-radius: 8px;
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

.no-data {
  padding: 40px 0;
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

.movie-score {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  background: linear-gradient(transparent, rgba(0, 0, 0, 0.8));
  color: #fff;
  padding: 8px;
  font-size: 12px;
  text-align: center;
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
