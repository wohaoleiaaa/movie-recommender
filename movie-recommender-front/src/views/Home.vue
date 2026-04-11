<template>
  <div class="home-container">
    <!-- 新用户修改昵称弹窗 -->
    <el-dialog
      v-model="nicknameDialogVisible"
      width="400px"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
      :show-close="false"
    >
      <template #header>
        <div class="dialog-header">
          <span class="dialog-title">设置你的专属昵称</span>
          <span class="skip-btn" @click="handleSkip">跳过</span>
        </div>
      </template>
      <el-form ref="nicknameFormRef" :model="nicknameForm" :rules="nicknameRules" label-width="80px">
        <el-form-item label="新昵称" prop="nickname">
          <el-input v-model="nicknameForm.nickname" placeholder="请输入你的昵称（1-20个字符）" clearable />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="handleUpdateNickname">确认设置</el-button>
      </template>
    </el-dialog>

    <el-container>
      <!-- 顶部导航 -->
      <el-header class="header">
        <div class="header-left">
          <h2>电影推荐系统</h2>
        </div>
        <div class="header-right">
          <el-button type="primary" @click="goToRecommend">
            <el-icon><Star /></el-icon>个性化推荐
          </el-button>
          <span class="user-name" @click="goToUserInfo">
            欢迎，{{ userInfo.nickname || userInfo.username }}
          </span>
          <el-button type="danger" size="small" @click="handleLogout">退出</el-button>
        </div>
      </el-header>

      <el-main class="main">
        <!-- 搜索和筛选区域 -->
        <el-card class="filter-card">
          <el-row :gutter="20" align="middle">
            <el-col :span="8">
              <el-input
                v-model="searchKeyword"
                placeholder="搜索电影名称..."
                clearable
                @keyup.enter="handleSearch"
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
              </el-input>
            </el-col>
            <el-col :span="8">
              <el-select
                v-model="selectedGenre"
                placeholder="选择电影类型"
                clearable
                @change="handleSearch"
                style="width: 100%"
              >
                <el-option
                  v-for="genre in genreList"
                  :key="genre"
                  :label="genre"
                  :value="genre"
                />
              </el-select>
            </el-col>
            <el-col :span="8">
              <el-button type="primary" @click="handleSearch">搜索</el-button>
              <el-button @click="resetSearch">重置</el-button>
            </el-col>
          </el-row>
        </el-card>

        <!-- 热门推荐区域（首页展示） -->
        <el-card class="section-card" v-if="!searchKeyword && !selectedGenre">
          <template #header>
            <div class="section-header">
              <span class="section-title">热门推荐</span>
              <el-button type="text" @click="goToRecommend">查看更多 ></el-button>
            </div>
          </template>
          <el-row :gutter="20">
            <el-col :span="4" v-for="movie in hotMovies" :key="movie.movie_id">
              <div class="movie-card" @click="openMovieDetail(movie)">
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

        <!-- 电影列表 -->
        <el-card class="section-card">
          <template #header>
            <div class="section-header">
              <span class="section-title">
                {{ searchKeyword || selectedGenre ? '搜索结果' : '全部电影' }}
                <span class="total-count">(共 {{ total }} 部)</span>
              </span>
            </div>
          </template>
          <el-row :gutter="20">
            <el-col :span="4" v-for="movie in movieList" :key="movie.movie_id">
              <div class="movie-card" @click="openMovieDetail(movie)">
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
          <!-- 分页 -->
          <el-pagination
            v-model:current-page="page"
            v-model:page-size="pageSize"
            :total="total"
            :page-sizes="[12, 24, 36, 48]"
            layout="total, sizes, prev, pager, next"
            @current-change="getMovieList"
            @size-change="getMovieList"
            style="margin-top: 20px; justify-content: center"
          />
        </el-card>
      </el-main>
    </el-container>

    <!-- 电影详情弹窗 -->
    <el-dialog v-model="detailDialogVisible" width="800px" :title="currentMovie.title" destroy-on-close>
      <div class="movie-detail" v-if="currentMovie.movie_id">
        <el-row :gutter="30">
          <el-col :span="8">
            <div class="detail-poster">
              <img v-if="currentMovie.poster_url" :src="currentMovie.poster_url" />
              <div v-else class="no-poster large">
                <el-icon size="80"><Film /></el-icon>
              </div>
            </div>
          </el-col>
          <el-col :span="16">
            <div class="detail-info">
              <h2>{{ currentMovie.title }}</h2>
              <el-descriptions :column="1" border size="small">
                <el-descriptions-item label="评分">
                  <el-rate v-model="currentMovie.avg_rating" disabled show-score />
                </el-descriptions-item>
                <el-descriptions-item label="类型">{{ formatGenres(currentMovie.genres) }}</el-descriptions-item>
                <el-descriptions-item label="上映年份">{{ currentMovie.release_date || '未知' }}</el-descriptions-item>
                <el-descriptions-item label="导演">{{ currentMovie.director || '未知' }}</el-descriptions-item>
                <el-descriptions-item label="主演">{{ formatActors(currentMovie.actors) }}</el-descriptions-item>
              </el-descriptions>
              <div class="detail-desc">
                <h4>剧情简介</h4>
                <p>{{ currentMovie.description || '暂无简介' }}</p>
              </div>
              <div class="detail-actions">
                <el-button
                  :type="currentMovie.is_favorite ? 'warning' : 'default'"
                  @click="toggleFavorite"
                >
                  <el-icon><Star /></el-icon>
                  {{ currentMovie.is_favorite ? '已收藏' : '收藏' }}
                </el-button>
                <el-button type="primary" @click="showRatingDialog">
                  <el-icon><Edit /></el-icon>
                  {{ currentMovie.user_rating ? '修改评分' : '评分' }}
                </el-button>
                <el-button @click="goToMovieDetail">查看详情</el-button>
              </div>
            </div>
          </el-col>
        </el-row>
      </div>
    </el-dialog>

    <!-- 评分弹窗 -->
    <el-dialog v-model="ratingDialogVisible" title="为电影评分" width="400px">
      <div class="rating-dialog">
        <p>{{ currentMovie.title }}</p>
        <el-rate v-model="userRating" :max="5" allow-half show-score />
      </div>
      <template #footer>
        <el-button @click="ratingDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitRating">提交评分</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Star, Search, Film, Edit } from '@element-plus/icons-vue'
import request from '../utils/request'

const router = useRouter()

// 用户信息
const userInfo = ref({})

// 电影列表数据
const movieList = ref([])
const hotMovies = ref([])
const page = ref(1)
const pageSize = ref(12)
const total = ref(0)

// 搜索筛选
const searchKeyword = ref('')
const selectedGenre = ref('')
const genreList = ref([])

// 电影详情弹窗
const detailDialogVisible = ref(false)
const currentMovie = ref({})

// 评分弹窗
const ratingDialogVisible = ref(false)
const userRating = ref(0)

// 昵称修改弹窗
const nicknameDialogVisible = ref(false)
const nicknameFormRef = ref(null)
const nicknameForm = reactive({ nickname: '' })
const nicknameRules = reactive({
  nickname: [
    { required: true, message: '请输入昵称', trigger: 'blur' },
    { min: 1, max: 20, message: '昵称长度在1-20个字符', trigger: 'blur' }
  ]
})

// ========================= 方法 =========================
const handleLogout = () => {
  localStorage.removeItem('userInfo')
  ElMessage.success('退出登录成功')
  router.push('/login')
}

const goToRecommend = () => router.push('/recommend')
const goToUserInfo = () => router.push('/user-info')

const handleSkip = () => {
  nicknameDialogVisible.value = false
  ElMessage.info('已跳过，你可以随时在个人中心修改昵称')
}

const handleUpdateNickname = async () => {
  const valid = await nicknameFormRef.value.validate().catch(() => false)
  if (!valid) return

  try {
    const res = await request.post('/user/update-nickname', {
      user_id: userInfo.value.user_id,
      nickname: nicknameForm.nickname
    })
    if (res.code === 200) {
      ElMessage.success(res.msg)
      userInfo.value.nickname = res.data.nickname
      localStorage.setItem('userInfo', JSON.stringify(userInfo.value))
      nicknameDialogVisible.value = false
    } else {
      ElMessage.error(res.msg)
    }
  } catch (error) {
    ElMessage.error('修改昵称失败')
  }
}

// 获取电影类型列表
const getGenreList = async () => {
  try {
    const res = await request.get('/movie/genres')
    if (res.code === 200) {
      genreList.value = res.data
    }
  } catch (error) {
    console.error('获取类型列表失败', error)
  }
}

// 获取热门电影
const getHotMovies = async () => {
  try {
    const res = await request.get('/recommend/hot', { params: { top_n: 6 } })
    if (res.code === 200) {
      hotMovies.value = res.data
    }
  } catch (error) {
    console.error('获取热门电影失败', error)
  }
}

// 获取电影列表
const getMovieList = async () => {
  try {
    const res = await request.get('/movie/list', {
      params: {
        page: page.value,
        page_size: pageSize.value,
        keyword: searchKeyword.value,
        genre: selectedGenre.value
      }
    })
    if (res.code === 200) {
      movieList.value = res.data.list
      total.value = res.data.total
    }
  } catch (error) {
    ElMessage.error('获取电影列表失败')
  }
}

const handleSearch = () => {
  page.value = 1
  getMovieList()
}

const resetSearch = () => {
  searchKeyword.value = ''
  selectedGenre.value = ''
  page.value = 1
  getMovieList()
}

// 格式化类型显示
const formatGenres = (genres) => {
  if (!genres) return '未知'
  return genres.split('|').slice(0, 3).join(' / ')
}

// 格式化演员显示
const formatActors = (actors) => {
  if (!actors) return '未知'
  return actors.split('|').slice(0, 3).join('、')
}

// 打开电影详情弹窗
const openMovieDetail = async (movie) => {
  try {
    const res = await request.get(`/movie/detail/${movie.movie_id}`, {
      params: { user_id: userInfo.value.user_id }
    })
    if (res.code === 200) {
      currentMovie.value = res.data
      detailDialogVisible.value = true
      // 记录浏览历史
      request.post('/interact/history', {
        user_id: userInfo.value.user_id,
        movie_id: movie.movie_id
      })
    }
  } catch (error) {
    ElMessage.error('获取电影详情失败')
  }
}

// 跳转到电影详情页
const goToMovieDetail = () => {
  detailDialogVisible.value = false
  router.push(`/movie/${currentMovie.value.movie_id}`)
}

// 收藏/取消收藏
const toggleFavorite = async () => {
  try {
    const res = await request.post('/interact/favorite/toggle', {
      user_id: userInfo.value.user_id,
      movie_id: currentMovie.value.movie_id
    })
    if (res.code === 200) {
      currentMovie.value.is_favorite = res.data.is_favorite
      ElMessage.success(res.msg)
    }
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

// 显示评分弹窗
const showRatingDialog = () => {
  userRating.value = currentMovie.value.user_rating || 0
  ratingDialogVisible.value = true
}

// 提交评分
const submitRating = async () => {
  if (userRating.value <= 0) {
    ElMessage.warning('请选择评分')
    return
  }
  try {
    const res = await request.post('/interact/rate', {
      user_id: userInfo.value.user_id,
      movie_id: currentMovie.value.movie_id,
      rating: userRating.value
    })
    if (res.code === 200) {
      ElMessage.success('评分成功')
      currentMovie.value.user_rating = userRating.value
      ratingDialogVisible.value = false
      getMovieList() // 刷新列表
    }
  } catch (error) {
    ElMessage.error('评分失败')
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

  // 新用户弹出昵称修改弹窗
  if (userInfo.value.nickname === '新用户') {
    nicknameDialogVisible.value = true
  }

  getGenreList()
  getHotMovies()
  getMovieList()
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
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
}
.header-left h2 { margin: 0; }
.header-right {
  display: flex;
  align-items: center;
  gap: 15px;
}
.user-name {
  cursor: pointer;
  color: #fff;
  text-decoration: underline;
}

.main {
  padding: 20px;
  background: #f5f7fa;
  min-height: calc(100vh - 60px);
}

.filter-card { margin-bottom: 20px; }
.section-card { margin-bottom: 20px; }
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.section-title {
  font-size: 18px;
  font-weight: 600;
}
.total-count {
  font-size: 14px;
  color: #909399;
  font-weight: normal;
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
  height: 200px;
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
.no-poster.large { height: 300px; }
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

/* 详情弹窗 */
.detail-poster img {
  width: 100%;
  border-radius: 8px;
}
.detail-info h2 { margin: 0 0 15px 0; }
.detail-desc {
  margin-top: 15px;
}
.detail-desc h4 { margin: 0 0 8px 0; }
.detail-desc p {
  color: #666;
  line-height: 1.6;
}
.detail-actions {
  margin-top: 20px;
  display: flex;
  gap: 10px;
}

/* 评分弹窗 */
.rating-dialog {
  text-align: center;
  padding: 20px 0;
}
.rating-dialog p {
  margin-bottom: 20px;
  font-size: 16px;
}

/* 昵称弹窗 */
.dialog-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.dialog-title { font-size: 16px; font-weight: 500; }
.skip-btn {
  color: #909399;
  cursor: pointer;
  font-size: 14px;
}
.skip-btn:hover { color: #606266; }
</style>
