<template>
  <div class="admin-page">
    <PageContainer wide>
      <AppHeader
        :user="userInfo"
        active-path="/admin"
        title="Movie Recommender"
        subtitle="运营后台"
        @logout="handleLogout"
      />

      <div class="admin-shell">
        <aside class="admin-nav surface-panel">
          <div class="admin-nav__copy">
            <span>Operations Console</span>
            <h2>后台导航</h2>
            <p>先看数据总览，再切进电影、用户和评论管理。</p>
          </div>

          <button
            v-for="item in menuItems"
            :key="item.key"
            type="button"
            class="nav-item"
            :class="{ 'nav-item--active': activeMenu === item.key }"
            @click="handleMenuSelect(item.key)"
          >
            <strong>{{ item.label }}</strong>
            <span>{{ item.desc }}</span>
          </button>
        </aside>

        <main class="admin-main">
          <template v-if="activeMenu === 'dashboard'">
            <section class="surface-panel admin-hero">
              <div class="admin-hero__copy">
                <span>Dashboard Overview</span>
                <h2>把数据运营感放到后台首页最前面</h2>
                <p>这里优先展示系统规模、热门电影表现和类型热度，让后台不再只是管理表格，而是带有明显的数据产品气质。</p>
              </div>
              <div class="admin-hero__meta">
                <div>
                  <span>当前管理员</span>
                  <strong>{{ userInfo.nickname || userInfo.username }}</strong>
                </div>
                <div>
                  <span>热门样本</span>
                  <strong class="mono-data">{{ hotMovies.length }}</strong>
                </div>
              </div>
            </section>

            <div class="metric-grid metric-grid--4">
              <StatsCard title="用户总数" :value="stats.user_count || 0" hint="系统当前活跃账户规模" tone="primary">
                <template #icon><el-icon><User /></el-icon></template>
              </StatsCard>
              <StatsCard title="电影总数" :value="stats.movie_count || 0" hint="可参与推荐与管理的内容数量" tone="secondary">
                <template #icon><el-icon><Film /></el-icon></template>
              </StatsCard>
              <StatsCard title="评分总数" :value="stats.rating_count || 0" hint="个性化推荐最重要的信号来源" tone="accent">
                <template #icon><el-icon><Star /></el-icon></template>
              </StatsCard>
              <StatsCard title="评论总数" :value="stats.comment_count || 0" hint="反映社区互动和审核压力" tone="success">
                <template #icon><el-icon><ChatDotRound /></el-icon></template>
              </StatsCard>
            </div>

            <div class="dashboard-grid">
              <ChartPanel
                eyebrow="Hot Movie Curve"
                title="热门电影热度对比"
                subtitle="用评分人数和浏览量两条指标并列展示，更适合说明热门电影的综合热度。"
              >
                <div class="bar-chart">
                  <article v-for="item in topMovieBars" :key="item.title" class="bar-chart__item">
                    <div class="bar-chart__copy">
                      <strong>{{ item.title }}</strong>
                      <span>{{ item.avg_rating || '暂无' }} 分</span>
                    </div>
                    <div class="bar-chart__bars">
                      <div class="bar-row">
                        <span>评分人数</span>
                        <div class="bar-track">
                          <div class="bar-fill bar-fill--primary" :style="{ width: `${item.ratingPercent}%` }"></div>
                        </div>
                        <strong class="mono-data">{{ item.rating_count || 0 }}</strong>
                      </div>
                      <div class="bar-row">
                        <span>浏览次数</span>
                        <div class="bar-track">
                          <div class="bar-fill bar-fill--secondary" :style="{ width: `${item.viewPercent}%` }"></div>
                        </div>
                        <strong class="mono-data">{{ item.view_count || 0 }}</strong>
                      </div>
                    </div>
                  </article>
                </div>
              </ChartPanel>

              <ChartPanel
                eyebrow="Genre Signal"
                title="热门题材分布"
                subtitle="根据当前热门电影榜单抽取类型热度，突出系统内容池的类型结构。"
              >
                <div class="genre-bars">
                  <article v-for="item in genreDistribution" :key="item.genre" class="genre-bars__item">
                    <div class="genre-bars__copy">
                      <strong>{{ item.genre }}</strong>
                      <span class="mono-data">{{ item.count }}</span>
                    </div>
                    <div class="bar-track">
                      <div class="bar-fill bar-fill--accent" :style="{ width: `${item.percent}%` }"></div>
                    </div>
                  </article>
                </div>
              </ChartPanel>
            </div>

            <ChartPanel
              eyebrow="Leaderboard"
              title="热门电影 TOP 10"
              subtitle="前三名会被额外强调，方便在答辩展示时说明热门内容与平台热度。"
            >
              <LeaderboardList :items="hotMovies" />
            </ChartPanel>
          </template>

          <section v-if="activeMenu === 'movies'" class="surface-panel section-shell">
            <SectionHeader
              eyebrow="Movie Management"
              title="电影管理"
              subtitle="新增、编辑和上下架操作都会同步影响推荐系统中的可用电影集合。"
            >
              <template #action>
                <div class="toolbar">
                  <el-input
                    v-model="movieSearchKeyword"
                    placeholder="搜索电影名称"
                    class="toolbar__search"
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
                    <el-icon><Plus /></el-icon>
                    添加电影
                  </el-button>
                </div>
              </template>
            </SectionHeader>

            <el-table :data="movies" stripe style="width: 100%" v-loading="tableLoading">
              <el-table-column prop="movie_id" label="ID" width="100" />
              <el-table-column prop="title" label="电影名称" min-width="220" />
              <el-table-column prop="genres" label="类型" min-width="160">
                <template #default="{ row }">
                  {{ formatGenres(row.genres) }}
                </template>
              </el-table-column>
              <el-table-column prop="release_date" label="上映年份" width="120" />
              <el-table-column prop="avg_rating" label="评分" width="100" />
              <el-table-column prop="status" label="状态" width="110">
                <template #default="{ row }">
                  <el-tag :type="row.status === 1 ? 'success' : 'danger'">
                    {{ row.status === 1 ? '正常' : '下架' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="220" fixed="right">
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

            <div class="pagination-wrap">
              <el-pagination
                v-model:current-page="moviePage"
                :total="movieTotal"
                :page-size="moviePageSize"
                layout="prev, pager, next, total"
                @current-change="getMovies"
              />
            </div>
          </section>

          <section v-if="activeMenu === 'users'" class="surface-panel section-shell">
            <SectionHeader
              eyebrow="User Management"
              title="用户管理"
              subtitle="后台需要快速识别角色、状态和注册时间，并支持直接启停账号。"
            >
              <template #action>
                <div class="toolbar">
                  <el-input
                    v-model="userSearchKeyword"
                    placeholder="搜索用户名或昵称"
                    class="toolbar__search"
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
              </template>
            </SectionHeader>

            <el-table :data="users" stripe style="width: 100%" v-loading="tableLoading">
              <el-table-column prop="user_id" label="ID" width="90" />
              <el-table-column prop="username" label="用户名" min-width="150" />
              <el-table-column prop="nickname" label="昵称" min-width="150" />
              <el-table-column prop="email" label="邮箱" min-width="220" />
              <el-table-column prop="role" label="角色" width="120">
                <template #default="{ row }">
                  <el-tag :type="row.role === 1 ? 'danger' : 'info'">
                    {{ row.role === 1 ? '管理员' : '普通用户' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="status" label="状态" width="120">
                <template #default="{ row }">
                  <el-tag :type="row.status === 1 ? 'success' : 'danger'">
                    {{ row.status === 1 ? '正常' : '禁用' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="create_time" label="注册时间" min-width="180" />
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

            <div class="pagination-wrap">
              <el-pagination
                v-model:current-page="userPage"
                :total="userTotal"
                :page-size="userPageSize"
                layout="prev, pager, next, total"
                @current-change="getUsers"
              />
            </div>
          </section>

          <section v-if="activeMenu === 'comments'" class="surface-panel section-shell">
            <SectionHeader
              eyebrow="Comment Review"
              title="评论审核"
              subtitle="评论现在使用真实三态：待审核、已通过和已隐藏。这里按状态筛选并直接处理。"
            >
              <template #action>
                <div class="toolbar">
                  <el-select
                    v-model="commentFilter"
                    placeholder="筛选评论状态"
                    style="width: 180px"
                    @change="handleCommentFilterChange"
                  >
                    <el-option label="全部" value="all" />
                    <el-option label="待审核" value="pending" />
                    <el-option label="已通过" value="approved" />
                    <el-option label="已隐藏" value="hidden" />
                  </el-select>
                </div>
              </template>
            </SectionHeader>

            <el-table :data="comments" stripe style="width: 100%" v-loading="tableLoading">
              <el-table-column prop="id" label="ID" width="90" />
              <el-table-column prop="movie_title" label="电影" min-width="180" />
              <el-table-column prop="nickname" label="用户" width="140" />
              <el-table-column prop="content" label="评论内容" min-width="320" />
              <el-table-column prop="status" label="状态" width="120">
                <template #default="{ row }">
                  <el-tag :type="row.status === 1 ? 'success' : row.status === 2 ? 'warning' : 'danger'">
                    {{ row.status === 1 ? '已通过' : row.status === 2 ? '待审核' : '已隐藏' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="create_time" label="评论时间" min-width="180" />
              <el-table-column label="操作" width="240" fixed="right">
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

            <div class="pagination-wrap">
              <el-pagination
                v-model:current-page="commentPage"
                :total="commentTotal"
                :page-size="commentPageSize"
                layout="prev, pager, next, total"
                @current-change="getComments"
              />
            </div>
          </section>
        </main>
      </div>
    </PageContainer>

    <el-dialog
      v-model="movieDialogVisible"
      :title="isEditMovie ? '编辑电影' : '添加电影'"
      width="620px"
    >
      <el-form :model="movieForm" label-width="100px">
        <el-form-item label="电影 ID">
          <el-input
            :model-value="isEditMovie ? movieForm.movie_id : '新增时后台自动生成'"
            disabled
          />
        </el-form-item>
        <el-form-item label="电影名称" required>
          <el-input v-model="movieForm.title" placeholder="请输入电影名称" />
        </el-form-item>
        <el-form-item label="电影类型">
          <el-input v-model="movieForm.genres" placeholder="多个类型用 | 分隔，例如 Action|Comedy" />
        </el-form-item>
        <el-form-item label="上映年份">
          <el-input v-model="movieForm.release_date" placeholder="例如 2024" />
        </el-form-item>
        <el-form-item label="导演">
          <el-input v-model="movieForm.director" placeholder="请输入导演" />
        </el-form-item>
        <el-form-item label="主演">
          <el-input v-model="movieForm.actors" placeholder="多个主演用 | 分隔" />
        </el-form-item>
        <el-form-item label="剧情简介">
          <el-input v-model="movieForm.description" type="textarea" :rows="4" placeholder="请输入剧情简介" />
        </el-form-item>
        <el-form-item label="海报 URL">
          <el-input v-model="movieForm.poster_url" placeholder="请输入海报地址" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="movieDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitMovieForm">保存</el-button>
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
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ChatDotRound, Film, Plus, Search, Star, User } from '@element-plus/icons-vue'
import ChartPanel from '../components/admin/ChartPanel.vue'
import LeaderboardList from '../components/admin/LeaderboardList.vue'
import StatsCard from '../components/common/StatsCard.vue'
import SectionHeader from '../components/common/SectionHeader.vue'
import AppHeader from '../components/layout/AppHeader.vue'
import PageContainer from '../components/layout/PageContainer.vue'
import request from '../utils/request'
import { loadUserInfo } from '../utils/auth'

const router = useRouter()

const userInfo = ref({})
const loading = ref(false)
const tableLoading = ref(false)
const activeMenu = ref('dashboard')
const stats = ref({})
const hotMovies = ref([])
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
const users = ref([])
const userPage = ref(1)
const userPageSize = ref(10)
const userTotal = ref(0)
const userSearchKeyword = ref('')
const comments = ref([])
const commentPage = ref(1)
const commentPageSize = ref(10)
const commentTotal = ref(0)
const commentFilter = ref('all')

const menuItems = [
  { key: 'dashboard', label: '数据总览', desc: '先看核心规模、热门电影和类型热度' },
  { key: 'movies', label: '电影管理', desc: '新增、编辑、上下架电影内容' },
  { key: 'users', label: '用户管理', desc: '控制账号状态与角色信息' },
  { key: 'comments', label: '评论审核', desc: '按三态审核用户评论内容' }
]

const topMovieBars = computed(() => {
  const list = hotMovies.value.slice(0, 5)
  const maxRatingCount = Math.max(...list.map(item => item.rating_count || 0), 1)
  const maxViewCount = Math.max(...list.map(item => item.view_count || 0), 1)

  return list.map(item => ({
    ...item,
    ratingPercent: Math.round(((item.rating_count || 0) / maxRatingCount) * 100),
    viewPercent: Math.round(((item.view_count || 0) / maxViewCount) * 100)
  }))
})

const genreDistribution = computed(() => {
  const counter = new Map()
  hotMovies.value.forEach(item => {
    if (!item.genres) return
    item.genres.split('|').forEach(genre => {
      counter.set(genre, (counter.get(genre) || 0) + 1)
    })
  })

  const sorted = [...counter.entries()].sort((a, b) => b[1] - a[1]).slice(0, 6)
  const max = Math.max(...sorted.map(([, count]) => count), 1)

  return sorted.map(([genre, count]) => ({
    genre,
    count,
    percent: Math.round((count / max) * 100)
  }))
})

const formatGenres = genres => {
  if (!genres) return '暂无类型信息'
  return genres.split('|').join(' · ')
}

const handleMenuSelect = key => {
  activeMenu.value = key
  switch (key) {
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
    default:
      break
  }
}

const getDashboardStats = async () => {
  loading.value = true
  try {
    const res = await request.get('/admin/stats')
    if (res.code === 200) {
      stats.value = res.data.stats || {}
      hotMovies.value = res.data.hot_movies || []
    } else {
      ElMessage.error(res.msg || '获取统计数据失败')
    }
  } catch (error) {
    console.error('获取后台统计失败', error)
    ElMessage.error('获取统计数据失败')
  } finally {
    loading.value = false
  }
}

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
      movies.value = res.data.list || []
      movieTotal.value = res.data.total || 0
    } else {
      ElMessage.error(res.msg || '获取电影列表失败')
    }
  } catch (error) {
    console.error('获取电影列表失败', error)
    ElMessage.error('获取电影列表失败')
  } finally {
    tableLoading.value = false
  }
}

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

const showEditMovieDialog = row => {
  isEditMovie.value = true
  movieForm.value = { ...row }
  movieDialogVisible.value = true
}

const submitMovieForm = async () => {
  if (!movieForm.value.title) {
    ElMessage.warning('请输入电影名称')
    return
  }

  try {
    const formData = { ...movieForm.value }
    const res = isEditMovie.value
      ? await request.post('/admin/movie/update', formData)
      : await request.post('/admin/movie/add', formData)

    if (res.code === 200) {
      const successText = isEditMovie.value
        ? res.msg
        : `${res.msg}${res.data?.movie_id ? `，电影 ID：${res.data.movie_id}` : ''}`
      ElMessage.success(successText)
      movieDialogVisible.value = false
      getMovies()
    } else {
      ElMessage.error(res.msg || '操作失败')
    }
  } catch (error) {
    console.error('提交电影表单失败', error)
    ElMessage.error('操作失败')
  }
}

const toggleMovieStatus = async row => {
  try {
    const newStatus = row.status === 1 ? 0 : 1
    const res = await request.post('/admin/movie/toggle-status', {
      movie_id: row.movie_id,
      status: newStatus
    })

    if (res.code === 200) {
      ElMessage.success(newStatus === 1 ? '电影已上架' : '电影已下架')
      getMovies()
    } else {
      ElMessage.error(res.msg || '状态更新失败')
    }
  } catch (error) {
    console.error('切换电影状态失败', error)
    ElMessage.error('状态更新失败')
  }
}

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
      users.value = res.data.list || []
      userTotal.value = res.data.total || 0
    } else {
      ElMessage.error(res.msg || '获取用户列表失败')
    }
  } catch (error) {
    console.error('获取用户列表失败', error)
    ElMessage.error('获取用户列表失败')
  } finally {
    tableLoading.value = false
  }
}

const toggleUserStatus = async row => {
  try {
    const newStatus = row.status === 1 ? 0 : 1
    const action = newStatus === 1 ? '启用' : '禁用'

    await ElMessageBox.confirm(`确定要${action}用户 “${row.username}” 吗？`, '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const res = await request.post('/admin/user/toggle-status', {
      target_user_id: row.user_id,
      status: newStatus
    })

    if (res.code === 200) {
      ElMessage.success(`${action}成功`)
      getUsers()
    } else {
      ElMessage.error(res.msg || '操作失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('切换用户状态失败', error)
      ElMessage.error('操作失败')
    }
  }
}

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
      comments.value = res.data.list || []
      commentTotal.value = res.data.total || 0
    } else {
      ElMessage.error(res.msg || '获取评论列表失败')
    }
  } catch (error) {
    console.error('获取评论列表失败', error)
    ElMessage.error('获取评论列表失败')
  } finally {
    tableLoading.value = false
  }
}

const handleCommentFilterChange = () => {
  commentPage.value = 1
  getComments()
}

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
      ElMessage.error(res.msg || '操作失败')
    }
  } catch (error) {
    console.error('更新评论状态失败', error)
    ElMessage.error('操作失败')
  }
}

const deleteComment = async row => {
  try {
    await ElMessageBox.confirm('确定要删除这条评论吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const res = await request.delete(`/admin/comment/${row.id}`)
    if (res.code === 200) {
      ElMessage.success('评论已删除')
      getComments()
    } else {
      ElMessage.error(res.msg || '删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除评论失败', error)
      ElMessage.error('删除失败')
    }
  }
}

const handleLogout = () => {
  request.post('/user/logout').finally(() => {
    localStorage.removeItem('userInfo')
    ElMessage.success('已退出登录')
    router.push('/login')
  })
}

onMounted(async () => {
  const user = await loadUserInfo()
  if (!user) {
    ElMessage.error('请先登录')
    router.push('/login')
    return
  }

  userInfo.value = user
  if (userInfo.value.role !== 1) {
    ElMessage.error('无权访问后台')
    router.push('/home')
    return
  }

  getDashboardStats()
})
</script>

<style scoped>
.admin-shell {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  gap: 24px;
  margin-top: 24px;
}

.admin-nav {
  display: grid;
  align-content: start;
  gap: 16px;
  padding: 24px;
  position: sticky;
  top: 24px;
}

.admin-nav__copy {
  display: grid;
  gap: 8px;
  margin-bottom: 8px;
}

.admin-nav__copy span {
  color: var(--color-secondary);
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.admin-nav__copy h2 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 30px;
}

.admin-nav__copy p {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.7;
}

.nav-item {
  display: grid;
  gap: 6px;
  padding: 16px 18px;
  border: 0;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.62);
  text-align: left;
  cursor: pointer;
  transition: transform 0.22s ease, background 0.22s ease;
}

.nav-item:hover {
  transform: translateY(-1px);
}

.nav-item strong {
  font-size: 16px;
}

.nav-item span {
  color: var(--color-text-soft);
  line-height: 1.6;
}

.nav-item--active {
  background: linear-gradient(135deg, rgba(20, 107, 115, 0.92), rgba(10, 72, 79, 0.9));
  color: #fff9f2;
  box-shadow: 0 20px 36px rgba(12, 53, 61, 0.2);
}

.nav-item--active span {
  color: rgba(255, 249, 242, 0.82);
}

.admin-main {
  display: grid;
  gap: 24px;
}

.admin-hero {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) auto;
  gap: 24px;
  padding: 30px;
}

.admin-hero__copy {
  display: grid;
  gap: 10px;
}

.admin-hero__copy span {
  color: var(--color-secondary);
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.admin-hero__copy h2 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 36px;
  line-height: 1.06;
}

.admin-hero__copy p {
  margin: 0;
  max-width: 56ch;
  color: var(--color-text-soft);
  line-height: 1.8;
}

.admin-hero__meta {
  display: grid;
  gap: 14px;
}

.admin-hero__meta div {
  min-width: 180px;
  padding: 18px;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.72);
}

.admin-hero__meta span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.admin-hero__meta strong {
  display: block;
  margin-top: 10px;
  font-size: 24px;
}

.dashboard-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 24px;
}

.bar-chart,
.genre-bars {
  display: grid;
  gap: 18px;
}

.bar-chart__item,
.genre-bars__item {
  display: grid;
  gap: 12px;
}

.bar-chart__copy,
.genre-bars__copy {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.bar-chart__copy strong,
.genre-bars__copy strong {
  font-size: 15px;
}

.bar-chart__copy span,
.genre-bars__copy span {
  color: var(--color-text-faint);
  font-size: 13px;
}

.bar-chart__bars {
  display: grid;
  gap: 10px;
}

.bar-row {
  display: grid;
  grid-template-columns: 70px minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
}

.bar-row span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.bar-track {
  height: 10px;
  border-radius: 999px;
  background: rgba(18, 52, 59, 0.08);
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: inherit;
}

.bar-fill--primary {
  background: linear-gradient(90deg, rgba(201, 109, 59, 0.95), rgba(169, 72, 29, 0.92));
}

.bar-fill--secondary {
  background: linear-gradient(90deg, rgba(20, 107, 115, 0.95), rgba(11, 75, 82, 0.9));
}

.bar-fill--accent {
  background: linear-gradient(90deg, rgba(242, 184, 75, 0.95), rgba(201, 109, 59, 0.9));
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
}

.toolbar__search {
  width: 320px;
}

.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 28px;
}

@media (max-width: 1280px) {
  .admin-shell,
  .dashboard-grid {
    grid-template-columns: 1fr;
  }

  .admin-nav {
    position: static;
  }
}

@media (max-width: 900px) {
  .admin-hero {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 767px) {
  .toolbar {
    width: 100%;
    flex-wrap: wrap;
    justify-content: flex-start;
  }

  .toolbar__search {
    width: 100%;
  }
}
</style>
