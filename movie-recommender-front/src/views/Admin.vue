<template>
  <div class="admin-page">
    <el-container>
      <!-- 顶部导航栏 -->
      <el-header class="header">
        <div class="header-left">
          <h2>电影推荐系统 - 管理后台</h2>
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
              :type="'warning'" 
              @click="router.push('/admin')"
              plain
            >
              管理后台
            </el-button>
          </div>
          <span class="user-name">{{ userInfo.nickname || userInfo.username }}</span>
          <el-tag type="danger" size="small">管理员</el-tag>
          <el-button @click="handleLogout" type="danger" size="small">退出</el-button>
        </div>
      </el-header>

      <el-container>
        <!-- 侧边栏 -->
        <el-aside width="200px" class="aside">
          <el-menu
            :default-active="activeMenu"
            class="admin-menu"
            @select="handleMenuSelect"
          >
            <el-menu-item index="dashboard">
              <el-icon><DataAnalysis /></el-icon>
              <span>数据统计</span>
            </el-menu-item>
            <el-menu-item index="movies">
              <el-icon><Film /></el-icon>
              <span>电影管理</span>
            </el-menu-item>
            <el-menu-item index="users">
              <el-icon><User /></el-icon>
              <span>用户管理</span>
            </el-menu-item>
            <el-menu-item index="comments">
              <el-icon><ChatDotRound /></el-icon>
              <span>评论审核</span>
            </el-menu-item>
          </el-menu>
        </el-aside>

        <!-- 主内容区 -->
        <el-main class="main" v-loading="loading">
          <!-- 数据统计面板 -->
          <div v-if="activeMenu === 'dashboard'" class="dashboard">
            <el-row :gutter="20">
              <el-col :span="6">
                <el-card class="stat-card">
                  <div class="stat-content">
                    <div class="stat-icon user">
                      <el-icon size="40"><User /></el-icon>
                    </div>
                    <div class="stat-info">
                      <div class="stat-value">{{ stats.user_count || 0 }}</div>
                      <div class="stat-label">用户总数</div>
                    </div>
                  </div>
                </el-card>
              </el-col>
              <el-col :span="6">
                <el-card class="stat-card">
                  <div class="stat-content">
                    <div class="stat-icon movie">
                      <el-icon size="40"><Film /></el-icon>
                    </div>
                    <div class="stat-info">
                      <div class="stat-value">{{ stats.movie_count || 0 }}</div>
                      <div class="stat-label">电影总数</div>
                    </div>
                  </div>
                </el-card>
              </el-col>
              <el-col :span="6">
                <el-card class="stat-card">
                  <div class="stat-content">
                    <div class="stat-icon rating">
                      <el-icon size="40"><Star /></el-icon>
                    </div>
                    <div class="stat-info">
                      <div class="stat-value">{{ stats.rating_count || 0 }}</div>
                      <div class="stat-label">评分总数</div>
                    </div>
                  </div>
                </el-card>
              </el-col>
              <el-col :span="6">
                <el-card class="stat-card">
                  <div class="stat-content">
                    <div class="stat-icon comment">
                      <el-icon size="40"><ChatDotRound /></el-icon>
                    </div>
                    <div class="stat-info">
                      <div class="stat-value">{{ stats.comment_count || 0 }}</div>
                      <div class="stat-label">评论总数</div>
                    </div>
                  </div>
                </el-card>
              </el-col>
            </el-row>

            <!-- 热门电影排行 -->
            <el-card class="section-card">
              <template #header>
                <span class="section-title">热门电影 TOP 10</span>
              </template>
              <el-table :data="hotMovies" stripe style="width: 100%">
                <el-table-column prop="rank" label="排名" width="80" />
                <el-table-column prop="title" label="电影名称" />
                <el-table-column prop="avg_rating" label="评分" width="100">
                  <template #default="{ row }">
                    <el-rate :model-value="row.avg_rating" :max="10" allow-half disabled show-score />
                  </template>
                </el-table-column>
                <el-table-column prop="rating_count" label="评分人数" width="120" />
                <el-table-column prop="view_count" label="浏览次数" width="120" />
              </el-table>
            </el-card>
          </div>

          <!-- 电影管理 -->
          <div v-if="activeMenu === 'movies'" class="movie-management">
            <div class="toolbar">
              <el-input
                v-model="movieSearchKeyword"
                placeholder="搜索电影名称..."
                style="width: 300px"
                clearable
                @keyup.enter="getMovies"
              >
                <template #append>
                  <el-button @click="getMovies">
                    <el-icon><Search /></el-icon>
                  </el-button>
                </template>
              </el-input>
              <el-button type="primary" @click="showAddMovieDialog">
                <el-icon><Plus /></el-icon> 添加电影
              </el-button>
            </div>

            <el-table :data="movies" stripe style="width: 100%" v-loading="tableLoading">
              <el-table-column prop="movie_id" label="ID" width="80" />
              <el-table-column prop="title" label="电影名称" min-width="200" />
              <el-table-column prop="genres" label="类型" width="150">
                <template #default="{ row }">
                  {{ formatGenres(row.genres) }}
                </template>
              </el-table-column>
              <el-table-column prop="release_date" label="上映年份" width="100" />
              <el-table-column prop="avg_rating" label="评分" width="100">
                <template #default="{ row }">
                  {{ row.avg_rating || '暂无' }}
                </template>
              </el-table-column>
              <el-table-column prop="status" label="状态" width="100">
                <template #default="{ row }">
                  <el-tag :type="row.status === 1 ? 'success' : 'danger'">
                    {{ row.status === 1 ? '正常' : '下架' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="200" fixed="right">
                <template #default="{ row }">
                  <el-button size="small" @click="showEditMovieDialog(row)">编辑</el-button>
                  <el-button
                    size="small"
                    :type="row.status === 1 ? 'warning' : 'success'"
                    @click="toggleMovieStatus(row)"
                  >
                    {{ row.status === 1 ? '下架' : '上架' }}
                  </el-button>
                </template>
              </el-table-column>
            </el-table>

            <el-pagination
              v-model:current-page="moviePage"
              :total="movieTotal"
              :page-size="moviePageSize"
              layout="prev, pager, next, total"
              @current-change="getMovies"
              style="margin-top: 20px; justify-content: center"
            />
          </div>

          <!-- 用户管理 -->
          <div v-if="activeMenu === 'users'" class="user-management">
            <div class="toolbar">
              <el-input
                v-model="userSearchKeyword"
                placeholder="搜索用户名..."
                style="width: 300px"
                clearable
                @keyup.enter="getUsers"
              >
                <template #append>
                  <el-button @click="getUsers">
                    <el-icon><Search /></el-icon>
                  </el-button>
                </template>
              </el-input>
            </div>

            <el-table :data="users" stripe style="width: 100%" v-loading="tableLoading">
              <el-table-column prop="user_id" label="ID" width="80" />
              <el-table-column prop="username" label="用户名" width="150" />
              <el-table-column prop="nickname" label="昵称" width="150" />
              <el-table-column prop="email" label="邮箱" width="200" />
              <el-table-column prop="role" label="角色" width="100">
                <template #default="{ row }">
                  <el-tag :type="row.role === 1 ? 'danger' : 'info'">
                    {{ row.role === 1 ? '管理员' : '普通用户' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="status" label="状态" width="100">
                <template #default="{ row }">
                  <el-tag :type="row.status === 1 ? 'success' : 'danger'">
                    {{ row.status === 1 ? '正常' : '禁用' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="create_time" label="注册时间" width="180" />
              <el-table-column label="操作" width="150" fixed="right">
                <template #default="{ row }">
                  <el-button
                    size="small"
                    :type="row.status === 1 ? 'warning' : 'success'"
                    @click="toggleUserStatus(row)"
                  >
                    {{ row.status === 1 ? '禁用' : '启用' }}
                  </el-button>
                </template>
              </el-table-column>
            </el-table>

            <el-pagination
              v-model:current-page="userPage"
              :total="userTotal"
              :page-size="userPageSize"
              layout="prev, pager, next, total"
              @current-change="getUsers"
              style="margin-top: 20px; justify-content: center"
            />
          </div>

          <!-- 评论审核 -->
          <div v-if="activeMenu === 'comments'" class="comment-management">
            <div class="toolbar">
              <el-select
                v-model="commentFilter"
                placeholder="筛选评论"
                style="width: 200px"
                @change="handleCommentFilterChange"
              >
                <el-option label="全部" value="all" />
                <el-option label="未审核" value="pending" />
                <el-option label="已通过" value="approved" />
                <el-option label="已隐藏" value="hidden" />
              </el-select>
            </div>

            <el-table :data="comments" stripe style="width: 100%" v-loading="tableLoading">
              <el-table-column prop="id" label="ID" width="80" />
              <el-table-column prop="movie_title" label="电影" width="200" />
              <el-table-column prop="nickname" label="用户" width="120" />
              <el-table-column prop="content" label="评论内容" min-width="300" />
              <el-table-column prop="status" label="状态" width="100">
                <template #default="{ row }">
                  <el-tag :type="row.status === 1 ? 'success' : row.status === 2 ? 'warning' : 'danger'">
                    {{ row.status === 1 ? '已通过' : row.status === 2 ? '待审核' : '已隐藏' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="create_time" label="评论时间" width="180" />
              <el-table-column label="操作" width="220" fixed="right">
                <template #default="{ row }">
                  <el-button
                    v-if="row.status === 2"
                    size="small"
                    type="success"
                    @click="updateCommentStatus(row, 1)"
                  >
                    通过
                  </el-button>
                  <el-button
                    v-if="row.status !== 0"
                    size="small"
                    type="warning"
                    @click="updateCommentStatus(row, 0)"
                  >
                    隐藏
                  </el-button>
                  <el-button
                    v-else
                    size="small"
                    type="success"
                    @click="updateCommentStatus(row, 1)"
                  >
                    显示
                  </el-button>
                  <el-button size="small" type="danger" @click="deleteComment(row)">
                    删除
                  </el-button>
                </template>
              </el-table-column>
            </el-table>

            <el-pagination
              v-model:current-page="commentPage"
              :total="commentTotal"
              :page-size="commentPageSize"
              layout="prev, pager, next, total"
              @current-change="getComments"
              style="margin-top: 20px; justify-content: center"
            />
          </div>
        </el-main>
      </el-container>
    </el-container>

    <!-- 添加/编辑电影对话框 -->
    <el-dialog
      v-model="movieDialogVisible"
      :title="isEditMovie ? '编辑电影' : '添加电影'"
      width="600px"
    >
      <el-form :model="movieForm" label-width="100px">
        <el-form-item label="电影ID">
          <el-input
            :model-value="isEditMovie ? movieForm.movie_id : '新增时后台自动生成'"
            disabled
          />
        </el-form-item>
        <el-form-item label="电影名称" required>
          <el-input v-model="movieForm.title" placeholder="请输入电影名称" />
        </el-form-item>
        <el-form-item label="电影类型">
          <el-input v-model="movieForm.genres" placeholder="多个类型用|分隔，如：Action|Comedy" />
        </el-form-item>
        <el-form-item label="上映年份">
          <el-input v-model="movieForm.release_date" placeholder="如：2024" />
        </el-form-item>
        <el-form-item label="导演">
          <el-input v-model="movieForm.director" placeholder="请输入导演" />
        </el-form-item>
        <el-form-item label="主演">
          <el-input v-model="movieForm.actors" placeholder="多个演员用|分隔" />
        </el-form-item>
        <el-form-item label="剧情简介">
          <el-input
            v-model="movieForm.description"
            type="textarea"
            :rows="4"
            placeholder="请输入剧情简介"
          />
        </el-form-item>
        <el-form-item label="海报URL">
          <el-input v-model="movieForm.poster_url" placeholder="请输入海报图片URL" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="movieDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitMovieForm">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
export default {
  name: 'AdminView'
}
</script>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  DataAnalysis,
  Film,
  User,
  ChatDotRound,
  Star,
  Search,
  Plus
} from '@element-plus/icons-vue'
import request from '../utils/request'

const router = useRouter()
const userInfo = ref({})
const loading = ref(false)
const tableLoading = ref(false)
const activeMenu = ref('dashboard')

// 统计数据
const stats = ref({})
const hotMovies = ref([])

// 电影管理
const movies = ref([])
const moviePage = ref(1)
const moviePageSize = ref(10)
const movieTotal = ref(0)
const movieSearchKeyword = ref('')
const movieDialogVisible = ref(false)
const isEditMovie = ref(false)
const movieForm = ref({
  movie_id: null,
  title: '',
  genres: '',
  release_date: '',
  director: '',
  actors: '',
  description: '',
  poster_url: ''
})

// 用户管理
const users = ref([])
const userPage = ref(1)
const userPageSize = ref(10)
const userTotal = ref(0)
const userSearchKeyword = ref('')

// 评论管理
const comments = ref([])
const commentPage = ref(1)
const commentPageSize = ref(10)
const commentTotal = ref(0)
const commentFilter = ref('all')

// ========================= 方法 =========================

// 格式化类型
const formatGenres = (genres) => {
  if (!genres) return '未知'
  return genres.split('|').join(' / ')
}

// 菜单选择
const handleMenuSelect = (index) => {
  activeMenu.value = index
  switch (index) {
    case 'dashboard':
      getDashboardStats()
      break
    case 'movies':
      getMovies()
      break
    case 'users':
      getUsers()
      break
    case 'comments':
      getComments()
      break
  }
}

// 获取统计数据
const getDashboardStats = async () => {
  loading.value = true
  try {
    const res = await request.get('/admin/stats')
    if (res.code === 200) {
      stats.value = res.data.stats
      hotMovies.value = res.data.hot_movies
    } else {
      ElMessage.error(res.msg || '获取统计数据失败')
    }
  } catch (error) {
    console.error('获取统计数据失败', error)
    ElMessage.error('获取统计数据失败，请检查后端服务')
  } finally {
    loading.value = false
  }
}

// 获取电影列表
const getMovies = async () => {
  tableLoading.value = true
  try {
    const res = await request.get('/admin/movies', {
      params: {
        page: moviePage.value,
        page_size: moviePageSize.value,
        keyword: movieSearchKeyword.value
      }
    })
    if (res.code === 200) {
      movies.value = res.data.list
      movieTotal.value = res.data.total
    } else {
      ElMessage.error(res.msg || '获取电影列表失败')
    }
  } catch (error) {
    console.error('获取电影列表失败', error)
    ElMessage.error('获取电影列表失败，请检查后端服务')
  } finally {
    tableLoading.value = false
  }
}

// 显示添加电影对话框
const showAddMovieDialog = () => {
  isEditMovie.value = false
  movieForm.value = {
    movie_id: null,
    title: '',
    genres: '',
    release_date: '',
    director: '',
    actors: '',
    description: '',
    poster_url: ''
  }
  movieDialogVisible.value = true
}

// 显示编辑电影对话框
const showEditMovieDialog = (row) => {
  isEditMovie.value = true
  movieForm.value = { ...row }
  movieDialogVisible.value = true
}

// 提交电影表单
const submitMovieForm = async () => {
  if (!movieForm.value.title) {
    ElMessage.warning('请输入电影名称')
    return
  }

  try {
    let res
    const formData = { ...movieForm.value }
    
    if (isEditMovie.value) {
      res = await request.post('/admin/movie/update', formData)
    } else {
      res = await request.post('/admin/movie/add', formData)
    }

    if (res.code === 200) {
      const successText = isEditMovie.value
        ? res.msg
        : `${res.msg}${res.data?.movie_id ? `，电影ID：${res.data.movie_id}` : ''}`
      ElMessage.success(successText)
      movieDialogVisible.value = false
      getMovies()
    } else {
      ElMessage.error(res.msg)
    }
  } catch (error) {
    console.error('提交失败', error)
    ElMessage.error('操作失败')
  }
}

// 切换电影状态
const toggleMovieStatus = async (row) => {
  try {
    const newStatus = row.status === 1 ? 0 : 1
    const res = await request.post('/admin/movie/toggle-status', {
      movie_id: row.movie_id,
      status: newStatus
    })

    if (res.code === 200) {
      ElMessage.success(newStatus === 1 ? '已上架' : '已下架')
      getMovies()
    } else {
      ElMessage.error(res.msg)
    }
  } catch (error) {
    console.error('操作失败', error)
    ElMessage.error('操作失败')
  }
}

// 获取用户列表
const getUsers = async () => {
  tableLoading.value = true
  try {
    const res = await request.get('/admin/users', {
      params: {
        page: userPage.value,
        page_size: userPageSize.value,
        keyword: userSearchKeyword.value
      }
    })
    if (res.code === 200) {
      users.value = res.data.list
      userTotal.value = res.data.total
    } else {
      ElMessage.error(res.msg || '获取用户列表失败')
    }
  } catch (error) {
    console.error('获取用户列表失败', error)
    ElMessage.error('获取用户列表失败，请检查后端服务')
  } finally {
    tableLoading.value = false
  }
}

// 切换用户状态
const toggleUserStatus = async (row) => {
  try {
    const newStatus = row.status === 1 ? 0 : 1
    const action = newStatus === 1 ? '启用' : '禁用'
    
    await ElMessageBox.confirm(`确定要${action}用户 "${row.username}" 吗？`, '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const res = await request.post('/admin/user/toggle-status', {
      target_user_id: row.user_id,       // 目标用户ID（要操作的用户）
      status: newStatus
    })

    if (res.code === 200) {
      ElMessage.success(`${action}成功`)
      getUsers()
    } else {
      ElMessage.error(res.msg)
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('操作失败', error)
      ElMessage.error('操作失败')
    }
  }
}

// 获取评论列表
const getComments = async () => {
  tableLoading.value = true
  try {
    const params = {
      page: commentPage.value,
      page_size: commentPageSize.value
    }
    
    if (commentFilter.value !== 'all') {
      params.filter = commentFilter.value
    }

    const res = await request.get('/admin/comments', { params })
    if (res.code === 200) {
      comments.value = res.data.list
      commentTotal.value = res.data.total
    } else {
      ElMessage.error(res.msg || '获取评论列表失败')
    }
  } catch (error) {
    console.error('获取评论列表失败', error)
    ElMessage.error('获取评论列表失败，请检查后端服务')
  } finally {
    tableLoading.value = false
  }
}

const handleCommentFilterChange = () => {
  commentPage.value = 1
  getComments()
}

// 更新评论状态
const updateCommentStatus = async (row, status) => {
  try {
    const res = await request.post('/admin/comment/toggle-status', {
      comment_id: row.id,
      status
    })

    if (res.code === 200) {
      ElMessage.success(res.msg || '操作成功')
      getComments()
    } else {
      ElMessage.error(res.msg)
    }
  } catch (error) {
    console.error('操作失败', error)
    ElMessage.error('操作失败')
  }
}

// 删除评论
const deleteComment = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除这条评论吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const res = await request.delete(`/admin/comment/${row.id}`)
    if (res.code === 200) {
      ElMessage.success('删除成功')
      getComments()
    } else {
      ElMessage.error(res.msg)
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败', error)
      ElMessage.error('删除失败')
    }
  }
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
  
  // 检查是否为管理员
  if (userInfo.value.role !== 1) {
    ElMessage.error('无权访问管理后台')
    router.push('/home')
    return
  }

  getDashboardStats()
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
  font-size: 20px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 15px;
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

.nav-buttons .el-button--warning {
  color: #fff;
  border-color: #ffd700;
  background: rgba(255, 215, 0, 0.2);
}

.user-name {
  font-size: 14px;
}

.aside {
  background: #fff;
  border-right: 1px solid #e4e7ed;
}

.admin-menu {
  border-right: none;
  height: 100%;
}

.main {
  padding: 20px;
  background: #f5f7fa;
  min-height: calc(100vh - 60px);
}

/* 统计卡片 */
.stat-card {
  margin-bottom: 20px;
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 15px;
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}

.stat-icon.user {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.stat-icon.movie {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.stat-icon.rating {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
}

.stat-icon.comment {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 5px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
}

.section-card {
  margin-top: 20px;
}

.section-title {
  font-size: 18px;
  font-weight: 600;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.dashboard,
.movie-management,
.user-management,
.comment-management {
  animation: fadeIn 0.3s ease-in;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
