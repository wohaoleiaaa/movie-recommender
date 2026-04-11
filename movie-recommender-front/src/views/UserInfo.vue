<template>
  <div class="user-info-container">
    <el-container>
      <!-- 顶部导航 -->
      <el-header class="header">
        <div class="header-left">
          <el-button @click="goBack" type="text" style="color: #fff">
            <el-icon><ArrowLeft /></el-icon> 返回首页
          </el-button>
          <h2>个人中心</h2>
        </div>
      </el-header>

      <el-main class="main">
        <el-row :gutter="20">
          <!-- 左侧用户信息卡片 -->
          <el-col :span="6">
            <el-card class="user-card">
              <div class="user-avatar">
                <el-avatar :size="80">{{ userInfo.nickname?.charAt(0) || 'U' }}</el-avatar>
              </div>
              <h3 class="user-nickname">{{ userInfo.nickname || userInfo.username }}</h3>
              <p class="user-username">@{{ userInfo.username }}</p>
              
              <el-divider />
              
              <div class="user-stats">
                <div class="stat-item">
                  <span class="stat-value">{{ userStats.rating_count }}</span>
                  <span class="stat-label">评分</span>
                </div>
                <div class="stat-item">
                  <span class="stat-value">{{ userStats.favorite_count }}</span>
                  <span class="stat-label">收藏</span>
                </div>
                <div class="stat-item">
                  <span class="stat-value">{{ userStats.comment_count }}</span>
                  <span class="stat-label">评论</span>
                </div>
              </div>
              
              <el-divider />
              
              <div class="user-actions">
                <el-button type="primary" @click="showEditNicknameDialog" block>
                  <el-icon><Edit /></el-icon> 修改昵称
                </el-button>
                <el-button @click="showChangePasswordDialog" block style="margin-top: 10px">
                  <el-icon><Lock /></el-icon> 修改密码
                </el-button>
              </div>
            </el-card>
          </el-col>

          <!-- 右侧内容区域 -->
          <el-col :span="18">
            <el-card>
              <el-tabs v-model="activeTab" @tab-change="handleTabChange">
                <!-- 我的收藏 -->
                <el-tab-pane label="我的收藏" name="favorites">
                  <div class="tab-content" v-loading="loading">
                    <el-empty v-if="favorites.length === 0" description="暂无收藏" />
                    <el-row :gutter="15" v-else>
                      <el-col :span="6" v-for="item in favorites" :key="item.movie_id">
                        <div class="movie-card" @click="goToMovie(item.movie_id)">
                          <div class="movie-poster">
                            <div class="no-poster"><el-icon size="30"><Film /></el-icon></div>
                            <div class="movie-rating">
                              <el-icon><Star /></el-icon>{{ item.avg_rating || '暂无' }}
                            </div>
                          </div>
                          <div class="movie-info">
                            <div class="movie-title">{{ item.title }}</div>
                            <div class="movie-meta">{{ item.favorite_time }}</div>
                          </div>
                        </div>
                      </el-col>
                    </el-row>
                    <el-pagination
                      v-if="favoritesTotal > 12"
                      v-model:current-page="favoritesPage"
                      :total="favoritesTotal"
                      :page-size="12"
                      layout="prev, pager, next"
                      @current-change="getFavorites"
                      style="margin-top: 20px; justify-content: center"
                    />
                  </div>
                </el-tab-pane>

                <!-- 浏览历史 -->
                <el-tab-pane label="浏览历史" name="history">
                  <div class="tab-content" v-loading="loading">
                    <el-empty v-if="history.length === 0" description="暂无浏览记录" />
                    <el-row :gutter="15" v-else>
                      <el-col :span="6" v-for="item in history" :key="item.movie_id">
                        <div class="movie-card" @click="goToMovie(item.movie_id)">
                          <div class="movie-poster">
                            <div class="no-poster"><el-icon size="30"><Film /></el-icon></div>
                            <div class="movie-rating">
                              <el-icon><Star /></el-icon>{{ item.avg_rating || '暂无' }}
                            </div>
                          </div>
                          <div class="movie-info">
                            <div class="movie-title">{{ item.title }}</div>
                            <div class="movie-meta">{{ item.last_view_time }}</div>
                          </div>
                        </div>
                      </el-col>
                    </el-row>
                    <el-pagination
                      v-if="historyTotal > 12"
                      v-model:current-page="historyPage"
                      :total="historyTotal"
                      :page-size="12"
                      layout="prev, pager, next"
                      @current-change="getHistory"
                      style="margin-top: 20px; justify-content: center"
                    />
                  </div>
                </el-tab-pane>

                <!-- 我的评分 -->
                <el-tab-pane label="我的评分" name="ratings">
                  <div class="tab-content" v-loading="loading">
                    <el-empty v-if="ratings.length === 0" description="暂无评分记录" />
                    <el-table v-else :data="ratings" stripe>
                      <el-table-column prop="title" label="电影名称" min-width="200">
                        <template #default="{ row }">
                          <span class="clickable" @click="goToMovie(row.movie_id)">{{ row.title }}</span>
                        </template>
                      </el-table-column>
                      <el-table-column prop="genres" label="类型" width="180">
                        <template #default="{ row }">
                          {{ formatGenres(row.genres) }}
                        </template>
                      </el-table-column>
                      <el-table-column prop="rating" label="我的评分" width="180">
                        <template #default="{ row }">
                          <el-rate :model-value="row.rating" disabled show-score />
                        </template>
                      </el-table-column>
                      <el-table-column prop="rating_time" label="评分时间" width="180" />
                    </el-table>
                    <el-pagination
                      v-if="ratingsTotal > 10"
                      v-model:current-page="ratingsPage"
                      :total="ratingsTotal"
                      :page-size="10"
                      layout="prev, pager, next"
                      @current-change="getRatings"
                      style="margin-top: 20px; justify-content: center"
                    />
                  </div>
                </el-tab-pane>
              </el-tabs>
            </el-card>
          </el-col>
        </el-row>
      </el-main>
    </el-container>

    <!-- 修改昵称弹窗 -->
    <el-dialog v-model="nicknameDialogVisible" title="修改昵称" width="400px">
      <el-form ref="nicknameFormRef" :model="nicknameForm" :rules="nicknameRules" label-width="80px">
        <el-form-item label="新昵称" prop="nickname">
          <el-input v-model="nicknameForm.nickname" placeholder="请输入新昵称（1-20个字符）" clearable />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="nicknameDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleUpdateNickname">确认修改</el-button>
      </template>
    </el-dialog>

    <!-- 修改密码弹窗 -->
    <el-dialog v-model="passwordDialogVisible" title="修改密码" width="400px">
      <el-form ref="passwordFormRef" :model="passwordForm" :rules="passwordRules" label-width="100px">
        <el-form-item label="原密码" prop="old_password">
          <el-input v-model="passwordForm.old_password" type="password" show-password placeholder="请输入原密码" />
        </el-form-item>
        <el-form-item label="新密码" prop="new_password">
          <el-input v-model="passwordForm.new_password" type="password" show-password placeholder="请输入新密码" />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirm_password">
          <el-input v-model="passwordForm.confirm_password" type="password" show-password placeholder="请再次输入新密码" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="passwordDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleChangePassword">确认修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, Edit, Lock, Star, Film } from '@element-plus/icons-vue'
import request from '../utils/request'

const router = useRouter()

const userInfo = ref({})
const userStats = ref({ rating_count: 0, favorite_count: 0, comment_count: 0, history_count: 0 })
const loading = ref(false)
const activeTab = ref('favorites')

// 收藏列表
const favorites = ref([])
const favoritesPage = ref(1)
const favoritesTotal = ref(0)

// 浏览历史
const history = ref([])
const historyPage = ref(1)
const historyTotal = ref(0)

// 评分记录
const ratings = ref([])
const ratingsPage = ref(1)
const ratingsTotal = ref(0)

// 修改昵称
const nicknameDialogVisible = ref(false)
const nicknameFormRef = ref(null)
const nicknameForm = reactive({ nickname: '' })
const nicknameRules = reactive({
  nickname: [
    { required: true, message: '请输入昵称', trigger: 'blur' },
    { min: 1, max: 20, message: '昵称长度在1-20个字符', trigger: 'blur' }
  ]
})

// 修改密码
const passwordDialogVisible = ref(false)
const passwordFormRef = ref(null)
const passwordForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: ''
})
const passwordRules = reactive({
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码至少6个字符', trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    {
      validator: (rule, value, callback) => {
        if (value !== passwordForm.new_password) {
          callback(new Error('两次输入的密码不一致'))
        } else {
          callback()
        }
      },
      trigger: 'blur'
    }
  ]
})

// ========================= 方法 =========================
const goBack = () => router.push('/home')
const goToMovie = (movieId) => router.push(`/movie/${movieId}`)

const formatGenres = (genres) => {
  if (!genres) return '未知'
  return genres.split('|').slice(0, 2).join(' / ')
}

// 获取用户统计
const getUserStats = async () => {
  try {
    const res = await request.get('/user/stats', {
      params: { user_id: userInfo.value.user_id }
    })
    if (res.code === 200) {
      userStats.value = res.data
    }
  } catch (error) {
    console.error('获取用户统计失败', error)
  }
}

// 获取收藏列表
const getFavorites = async () => {
  loading.value = true
  try {
    const res = await request.get('/interact/favorites', {
      params: { user_id: userInfo.value.user_id, page: favoritesPage.value, page_size: 12 }
    })
    if (res.code === 200) {
      favorites.value = res.data.list
      favoritesTotal.value = res.data.total
    }
  } catch (error) {
    console.error('获取收藏失败', error)
  } finally {
    loading.value = false
  }
}

// 获取浏览历史
const getHistory = async () => {
  loading.value = true
  try {
    const res = await request.get('/interact/history', {
      params: { user_id: userInfo.value.user_id, page: historyPage.value, page_size: 12 }
    })
    if (res.code === 200) {
      history.value = res.data.list
      historyTotal.value = res.data.total
    }
  } catch (error) {
    console.error('获取历史失败', error)
  } finally {
    loading.value = false
  }
}

// 获取评分记录
const getRatings = async () => {
  loading.value = true
  try {
    const res = await request.get('/interact/ratings', {
      params: { user_id: userInfo.value.user_id, page: ratingsPage.value, page_size: 10 }
    })
    if (res.code === 200) {
      ratings.value = res.data.list
      ratingsTotal.value = res.data.total
    }
  } catch (error) {
    console.error('获取评分记录失败', error)
  } finally {
    loading.value = false
  }
}

// Tab切换
const handleTabChange = (tab) => {
  if (tab === 'favorites') getFavorites()
  else if (tab === 'history') getHistory()
  else if (tab === 'ratings') getRatings()
}

// 显示修改昵称弹窗
const showEditNicknameDialog = () => {
  nicknameForm.nickname = userInfo.value.nickname
  nicknameDialogVisible.value = true
}

// 修改昵称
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

// 显示修改密码弹窗
const showChangePasswordDialog = () => {
  passwordForm.old_password = ''
  passwordForm.new_password = ''
  passwordForm.confirm_password = ''
  passwordDialogVisible.value = true
}

// 修改密码
const handleChangePassword = async () => {
  const valid = await passwordFormRef.value.validate().catch(() => false)
  if (!valid) return

  try {
    const res = await request.post('/user/change-password', {
      user_id: userInfo.value.user_id,
      old_password: passwordForm.old_password,
      new_password: passwordForm.new_password
    })
    if (res.code === 200) {
      ElMessage.success('密码修改成功，请重新登录')
      localStorage.removeItem('userInfo')
      router.push('/login')
    } else {
      ElMessage.error(res.msg)
    }
  } catch (error) {
    ElMessage.error('修改密码失败')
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
  
  getUserStats()
  getFavorites()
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

/* 用户信息卡片 */
.user-card { text-align: center; }
.user-avatar { margin-bottom: 15px; }
.user-nickname {
  margin: 0 0 5px 0;
  font-size: 20px;
}
.user-username {
  color: #909399;
  margin: 0;
}
.user-stats {
  display: flex;
  justify-content: space-around;
}
.stat-item { text-align: center; }
.stat-value {
  display: block;
  font-size: 24px;
  font-weight: bold;
  color: #409eff;
}
.stat-label {
  font-size: 12px;
  color: #909399;
}
.user-actions {
  padding: 0 10px;
}

/* Tab内容 */
.tab-content {
  min-height: 400px;
}

/* 电影卡片 */
.movie-card {
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s;
  margin-bottom: 15px;
  border: 1px solid #eee;
}
.movie-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}
.movie-poster {
  position: relative;
  height: 140px;
  background: #f0f0f0;
  display: flex;
  align-items: center;
  justify-content: center;
}
.no-poster {
  color: #c0c4cc;
}
.movie-rating {
  position: absolute;
  top: 5px;
  right: 5px;
  background: rgba(0, 0, 0, 0.7);
  color: #ffd700;
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 11px;
  display: flex;
  align-items: center;
  gap: 3px;
}
.movie-info {
  padding: 10px;
}
.movie-title {
  font-size: 13px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-bottom: 4px;
}
.movie-meta {
  font-size: 11px;
  color: #909399;
}

.clickable {
  color: #409eff;
  cursor: pointer;
}
.clickable:hover {
  text-decoration: underline;
}
</style>
