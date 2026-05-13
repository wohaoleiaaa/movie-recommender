<!-- 文件说明：前端页面组件：Admin 页面，负责对应业务页面的展示与交互。 -->
<template>
  <div class="admin-page">
    <PageContainer wide>
      <AppHeader
        :user="userInfo"
        active-path="/admin"
        title="电影推荐"
        subtitle="运营后台"
        @logout="handleLogout"
      />

      <div class="admin-shell">
        <aside class="admin-nav surface-panel">
          <div class="admin-nav__copy">
            <h2>后台导航</h2>
            <p>选择模块后可直接进行管理操作。</p>
          </div>

          <nav class="admin-menu" aria-label="后台菜单">
            <button
              v-for="item in menuItems"
              :key="item.key"
              type="button"
              class="admin-menu__item"
              :class="{ 'admin-menu__item--active': activeMenu === item.key }"
              @click="handleMenuSelect(item.key)"
            >
              <el-icon class="admin-menu__icon"><component :is="item.icon" /></el-icon>
              <span>{{ item.label }}</span>
            </button>
          </nav>
        </aside>

        <main class="admin-main">
          <template v-if="activeMenu === 'dashboard'">
            <section class="surface-panel dashboard-header" v-loading="loading">
              <div class="dashboard-header__copy">
                <h2>数据总览</h2>
                <p>快速查看平台规模、热门内容和审核状态。</p>
              </div>

              <div class="dashboard-header__meta">
                <article class="summary-item">
                  <span>当前管理员</span>
                  <strong>{{ userInfo.nickname || userInfo.username }}</strong>
                </article>
                <article class="summary-item">
                  <span>上架电影</span>
                  <strong class="mono-data">{{ stats.active_movie_count || 0 }}</strong>
                </article>
                <article class="summary-item">
                  <span>待审核评论</span>
                  <strong class="mono-data">{{ stats.pending_comment_count || 0 }}</strong>
                </article>
              </div>
            </section>

            <div class="metric-grid metric-grid--4">
              <StatsCard title="用户总数" :value="stats.user_count || 0" hint="注册账户规模" tone="primary">
                <template #icon><el-icon><User /></el-icon></template>
              </StatsCard>
              <StatsCard title="电影总数" :value="stats.movie_count || 0" hint="内容库规模" tone="secondary">
                <template #icon><el-icon><Film /></el-icon></template>
              </StatsCard>
              <StatsCard title="评分总数" :value="stats.rating_count || 0" hint="推荐信号总量" tone="accent">
                <template #icon><el-icon><Star /></el-icon></template>
              </StatsCard>
              <StatsCard title="评论总数" :value="stats.comment_count || 0" hint="社区互动量" tone="success">
                <template #icon><el-icon><ChatDotRound /></el-icon></template>
              </StatsCard>
            </div>

            <div class="dashboard-grid">
              <ChartPanel class="dashboard-panel dashboard-panel--hot" title="热门电影热度对比" subtitle="评分人数与浏览次数">
                <div v-if="topMovieBars.length" class="panel-content">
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
                </div>
                <div v-else class="chart-empty">暂无热门电影数据</div>
              </ChartPanel>

              <ChartPanel class="dashboard-panel dashboard-panel--genre" title="热门题材分布" subtitle="近 10 部热门电影题材占比">
                <div v-if="genreDistribution.length" class="panel-content">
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
                  <p class="panel-footnote">覆盖 {{ genreDistribution.length }} 个题材</p>
                </div>
                <div v-else class="chart-empty">暂无题材分布数据</div>
              </ChartPanel>
            </div>

            <section class="surface-panel section-shell admin-section admin-section--compact">
              <div class="admin-page-header admin-page-header--compact">
                <div class="admin-page-header__copy">
                  <h2>热门电影 TOP 10</h2>
                </div>
              </div>
              <LeaderboardList v-if="hotMovies.length" :items="hotMovies" />
              <div v-else class="chart-empty">暂无热门榜单数据</div>
            </section>
          </template>

          <section v-if="activeMenu === 'movies'" class="surface-panel section-shell admin-section">
            <div class="admin-page-header">
              <div class="admin-page-header__copy">
                <h2>电影管理</h2>
                <p>维护电影资料和上下架状态。</p>
              </div>
            </div>

            <div class="admin-toolbar">
              <el-input
                v-model="movieSearchKeyword"
                placeholder="搜索电影名称"
                class="toolbar__search"
                clearable
                @keyup.enter="handleMovieSearch"
              >
                <template #append>
                  <el-button @click="handleMovieSearch">
                    <el-icon><Search /></el-icon>
                  </el-button>
                </template>
              </el-input>

              <el-select
                v-model="movieGenreFilter"
                class="toolbar__select toolbar__select--genre"
                placeholder="筛选类型"
                filterable
                @change="handleMovieFilterChange"
              >
                <el-option label="全部类型" value="all" />
                <el-option
                  v-for="genre in movieFilterOptions.genres"
                  :key="genre"
                  :label="genre"
                  :value="genre"
                />
              </el-select>

              <el-select
                v-model="movieYearFilter"
                class="toolbar__select toolbar__select--year"
                placeholder="筛选年份"
                filterable
                @change="handleMovieFilterChange"
              >
                <el-option label="全部年份" value="all" />
                <el-option
                  v-for="year in movieFilterOptions.years"
                  :key="year"
                  :label="year"
                  :value="year"
                />
              </el-select>

              <div class="admin-toolbar__actions">
                <el-button plain @click="refreshCurrentList">
                  <el-icon><RefreshRight /></el-icon>
                  刷新
                </el-button>
                <el-button type="primary" @click="showAddMovieDialog">
                  <el-icon><Plus /></el-icon>
                  添加电影
                </el-button>
              </div>
            </div>

            <div class="table-wrapper table-wrapper--movies">
              <el-table :data="movies" class="admin-table" stripe style="width: 100%" table-layout="fixed" v-loading="tableLoading">
                <el-table-column prop="movie_id" label="ID" width="90" />
                <el-table-column prop="title" label="电影名称" min-width="210" />
                <el-table-column prop="genres" label="类型" min-width="170">
                  <template #default="{ row }">
                    {{ formatGenres(row.genres) }}
                  </template>
                </el-table-column>
                <el-table-column prop="release_date" label="上映年份" width="110" />
                <el-table-column prop="avg_rating" label="评分" width="90" />
                <el-table-column prop="status" label="状态" width="105">
                  <template #default="{ row }">
                    <el-tag
                      class="status-tag"
                      :class="row.status === 1 ? 'status-tag--primary' : 'status-tag--muted'"
                      effect="light"
                    >
                      {{ row.status === 1 ? '上架中' : '已下架' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column label="操作" width="280" fixed="right">
                  <template #default="{ row }">
                    <el-button size="small" plain @click="showEditMovieDialog(row)">编辑</el-button>
                    <el-button size="small" plain @click="showWatchSourceDialog(row)">观看来源</el-button>
                    <el-button
                      size="small"
                      :type="row.status === 1 ? 'warning' : 'primary'"
                      plain
                      @click="toggleMovieStatus(row)"
                    >
                      {{ row.status === 1 ? '下架' : '上架' }}
                    </el-button>
                  </template>
                </el-table-column>
              </el-table>
            </div>

            <div class="pagination-wrap">
              <el-pagination
                v-model:current-page="moviePage"
                :total="movieTotal"
                :page-size="moviePageSize"
                layout="prev, pager, next, jumper, total"
                @current-change="getMovies"
              />
            </div>
          </section>

          <section v-if="activeMenu === 'users'" class="surface-panel section-shell admin-section">
            <div class="admin-page-header">
              <div class="admin-page-header__copy">
                <h2>用户管理</h2>
                <p>快速筛选角色与状态，直接处理账号启停。</p>
              </div>
            </div>

            <div class="admin-toolbar">
              <el-input
                v-model="userSearchKeyword"
                placeholder="搜索用户名或昵称"
                class="toolbar__search"
                clearable
                @keyup.enter="handleUserSearch"
              >
                <template #append>
                  <el-button @click="handleUserSearch">
                    <el-icon><Search /></el-icon>
                  </el-button>
                </template>
              </el-input>

              <el-select
                v-model="userRoleFilter"
                class="toolbar__select"
                placeholder="筛选角色"
                @change="handleUserFilterChange"
              >
                <el-option label="全部角色" value="all" />
                <el-option label="管理员" value="1" />
                <el-option label="普通用户" value="0" />
              </el-select>

              <el-select
                v-model="userStatusFilter"
                class="toolbar__select"
                placeholder="筛选状态"
                @change="handleUserFilterChange"
              >
                <el-option label="全部状态" value="all" />
                <el-option label="正常" value="1" />
                <el-option label="已禁用" value="0" />
              </el-select>

              <div class="admin-toolbar__actions">
                <el-button plain @click="refreshCurrentList">
                  <el-icon><RefreshRight /></el-icon>
                  刷新
                </el-button>
              </div>
            </div>

            <div class="table-wrapper table-wrapper--users">
              <el-table :data="users" class="admin-table" stripe style="width: 100%" table-layout="fixed" v-loading="tableLoading">
                <el-table-column prop="user_id" label="ID" width="80" />
                <el-table-column prop="username" label="用户名" min-width="130" />
                <el-table-column prop="nickname" label="昵称" min-width="130" />
                <el-table-column prop="email" label="邮箱" min-width="210" />
                <el-table-column prop="role" label="角色" width="110">
                  <template #default="{ row }">
                    <el-tag
                      class="status-tag"
                      :class="row.role === 1 ? 'status-tag--secondary' : 'status-tag--muted'"
                      effect="light"
                    >
                      {{ row.role === 1 ? '管理员' : '普通用户' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="status" label="状态" width="110">
                  <template #default="{ row }">
                    <el-tag
                      class="status-tag"
                      :class="row.status === 1 ? 'status-tag--primary' : 'status-tag--muted'"
                      effect="light"
                    >
                      {{ row.status === 1 ? '正常' : '已禁用' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="create_time" label="注册时间" min-width="170" />
                <el-table-column label="操作" width="130" fixed="right">
                  <template #default="{ row }">
                    <el-button
                      size="small"
                      :type="row.status === 1 ? 'warning' : 'primary'"
                      plain
                      @click="toggleUserStatus(row)"
                    >
                      {{ row.status === 1 ? '禁用' : '启用' }}
                    </el-button>
                  </template>
                </el-table-column>
              </el-table>
            </div>

            <div class="pagination-wrap">
              <el-pagination
                v-model:current-page="userPage"
                :total="userTotal"
                :page-size="userPageSize"
                layout="prev, pager, next, jumper, total"
                @current-change="getUsers"
              />
            </div>
          </section>

          <section v-if="activeMenu === 'comments'" class="surface-panel section-shell admin-section">
            <div class="admin-page-header">
              <div class="admin-page-header__copy">
                <h2>评论审核</h2>
                <p>按状态筛选评论并快速处理。</p>
              </div>
            </div>

            <div class="admin-toolbar">
              <el-select
                v-model="commentFilter"
                class="toolbar__select"
                placeholder="筛选评论状态"
                @change="handleCommentFilterChange"
              >
                <el-option label="全部" value="all" />
                <el-option label="待审核" value="pending" />
                <el-option label="已通过" value="approved" />
                <el-option label="已隐藏" value="hidden" />
              </el-select>

              <div class="admin-toolbar__actions">
                <el-button type="success" plain @click="approvePendingComments">
                  <el-icon><Check /></el-icon>
                  全部通过
                </el-button>
                <el-button plain @click="refreshCurrentList">
                  <el-icon><RefreshRight /></el-icon>
                  刷新
                </el-button>
              </div>
            </div>

            <div class="table-wrapper table-wrapper--comments">
              <el-table :data="comments" class="admin-table admin-table--comments" stripe style="width: 100%" table-layout="fixed" v-loading="tableLoading">
                <el-table-column prop="id" label="ID" width="70" />
                <el-table-column prop="movie_title" label="电影" width="150" show-overflow-tooltip />
                <el-table-column prop="nickname" label="用户" width="96" show-overflow-tooltip />
                <el-table-column prop="content" label="评论内容" min-width="260">
                  <template #default="{ row }">
                    <p class="comment-content-cell">{{ row.content || '—' }}</p>
                  </template>
                </el-table-column>
                <el-table-column prop="status" label="状态" width="100">
                  <template #default="{ row }">
                    <el-tag
                      class="status-tag"
                      :class="
                        row.status === 1
                          ? 'status-tag--success'
                          : row.status === 2
                            ? 'status-tag--pending'
                            : 'status-tag--muted'
                      "
                      effect="light"
                    >
                      {{ row.status === 1 ? '已通过' : row.status === 2 ? '待审核' : '已隐藏' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="create_time" label="评论时间" width="160" />
                <el-table-column label="操作" width="188">
                  <template #default="{ row }">
                    <div class="comment-actions">
                      <el-button
                        v-if="row.status === 2"
                        size="small"
                        class="comment-action-btn"
                        type="success"
                        plain
                        @click="updateCommentStatus(row, 1)"
                      >
                        通过
                      </el-button>
                      <el-button
                        v-if="row.status === 2 || row.status === 1"
                        size="small"
                        class="comment-action-btn"
                        type="warning"
                        plain
                        @click="updateCommentStatus(row, 0)"
                      >
                        隐藏
                      </el-button>
                      <el-button
                        v-if="row.status === 0"
                        size="small"
                        class="comment-action-btn"
                        type="primary"
                        plain
                        @click="updateCommentStatus(row, 1)"
                      >
                        恢复
                      </el-button>
                      <el-button size="small" class="comment-action-btn" type="danger" plain @click="deleteComment(row)">
                        删除
                      </el-button>
                    </div>
                  </template>
                </el-table-column>
              </el-table>
            </div>

            <div class="pagination-wrap">
              <el-pagination
                v-model:current-page="commentPage"
                :total="commentTotal"
                :page-size="commentPageSize"
                layout="prev, pager, next, jumper, total"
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

    <el-dialog
      v-model="watchSourceDialogVisible"
      :title="`观看来源：${selectedWatchMovie?.title || ''}`"
      width="920px"
    >
      <div class="watch-source-admin">
        <div class="watch-source-admin__head">
          <div>
            <strong>{{ selectedWatchMovie?.title || '未选择电影' }}</strong>
            <span>电影 ID：{{ selectedWatchMovie?.movie_id || '-' }}</span>
          </div>
          <el-button type="primary" @click="showAddWatchSourceForm">
            <el-icon><Plus /></el-icon>
            添加来源
          </el-button>
        </div>

        <div class="table-wrapper table-wrapper--watch-sources">
          <el-table
            :data="watchSources"
            class="admin-table"
            stripe
            table-layout="fixed"
            style="width: 100%"
            v-loading="watchSourceLoading"
          >
            <el-table-column prop="platform_name" label="平台" width="120" />
            <el-table-column prop="source_type" label="类型" width="96">
              <template #default="{ row }">
                <el-tag effect="light" class="status-tag status-tag--primary">
                  {{ sourceTypeLabel(row.source_type) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="platform_url" label="链接" min-width="260" show-overflow-tooltip />
            <el-table-column prop="note" label="备注" min-width="180" show-overflow-tooltip />
            <el-table-column prop="sort_order" label="排序" width="80" />
            <el-table-column prop="status" label="状态" width="90">
              <template #default="{ row }">
                <el-tag
                  effect="light"
                  class="status-tag"
                  :class="row.status === 1 ? 'status-tag--success' : 'status-tag--muted'"
                >
                  {{ row.status === 1 ? '启用' : '停用' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="140">
              <template #default="{ row }">
                <el-button size="small" plain @click="showEditWatchSourceForm(row)">编辑</el-button>
                <el-button size="small" type="danger" plain @click="deleteWatchSource(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <div v-if="watchSourceFormVisible" class="watch-source-form-card">
          <div class="watch-source-form-card__title">
            {{ isEditWatchSource ? '编辑观看来源' : '添加观看来源' }}
          </div>
          <el-form :model="watchSourceForm" label-width="92px">
            <el-form-item label="平台名称" required>
              <el-input v-model="watchSourceForm.platform_name" placeholder="例如 哔哩哔哩 / 腾讯视频 / 爱奇艺" />
            </el-form-item>
            <el-form-item label="平台链接" required>
              <el-input v-model="watchSourceForm.platform_url" placeholder="请输入 http:// 或 https:// 开头的链接" />
            </el-form-item>
            <el-form-item label="来源类型">
              <el-select v-model="watchSourceForm.source_type" style="width: 100%">
                <el-option label="直接播放页" value="watch" />
                <el-option label="平台搜索页" value="search" />
                <el-option label="平台官网" value="homepage" />
              </el-select>
            </el-form-item>
            <el-form-item label="备注">
              <el-input v-model="watchSourceForm.note" placeholder="例如：可在平台内搜索片名 / 会员可看 / 片源可能变动" />
            </el-form-item>
            <div class="watch-source-form-grid">
              <el-form-item label="排序">
                <el-input-number v-model="watchSourceForm.sort_order" :min="0" :step="10" controls-position="right" />
              </el-form-item>
              <el-form-item label="启用状态">
                <el-switch
                  v-model="watchSourceForm.status"
                  :active-value="1"
                  :inactive-value="0"
                  active-text="启用"
                  inactive-text="停用"
                />
              </el-form-item>
            </div>
          </el-form>
          <div class="watch-source-form-actions">
            <el-button @click="watchSourceFormVisible = false">取消</el-button>
            <el-button type="primary" @click="submitWatchSourceForm">保存来源</el-button>
          </div>
        </div>
      </div>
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
import { ChatDotRound, Check, DataAnalysis, Film, Plus, RefreshRight, Search, Star, User } from '@element-plus/icons-vue'
import ChartPanel from '../components/admin/ChartPanel.vue'
import LeaderboardList from '../components/admin/LeaderboardList.vue'
import StatsCard from '../components/common/StatsCard.vue'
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
const movieGenreFilter = ref('all')
const movieYearFilter = ref('all')
const movieFilterOptions = ref({
  genres: [],
  years: []
})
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
const watchSourceDialogVisible = ref(false)
const watchSourceLoading = ref(false)
const watchSourceFormVisible = ref(false)
const isEditWatchSource = ref(false)
const selectedWatchMovie = ref(null)
const watchSources = ref([])
const watchSourceForm = ref({
  id: null,
  movie_id: null,
  platform_name: '',
  platform_url: '',
  source_type: 'search',
  note: '',
  sort_order: 0,
  status: 1
})
const users = ref([])
const userPage = ref(1)
const userPageSize = ref(10)
const userTotal = ref(0)
const userSearchKeyword = ref('')
const userRoleFilter = ref('all')
const userStatusFilter = ref('all')
const comments = ref([])
const commentPage = ref(1)
const commentPageSize = ref(10)
const commentTotal = ref(0)
const commentFilter = ref('all')

const menuItems = [
  { key: 'dashboard', label: '数据总览', icon: DataAnalysis },
  { key: 'movies', label: '电影管理', icon: Film },
  { key: 'users', label: '用户管理', icon: User },
  { key: 'comments', label: '评论审核', icon: ChatDotRound }
]

const topMovieBars = computed(() => {
  const list = hotMovies.value.slice(0, 4)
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
    item.genres
      .split('|')
      .map(genre => genre.trim())
      .filter(Boolean)
      .forEach(genre => {
        counter.set(genre, (counter.get(genre) || 0) + 1)
      })
  })

  const sorted = [...counter.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8)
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
  refreshCurrentList()
}

// 函数说明：处理「refreshCurrentList」相关逻辑。
const refreshCurrentList = () => {
  switch (activeMenu.value) {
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

// 函数说明：处理「handleMovieSearch」相关逻辑。
const handleMovieSearch = () => {
  moviePage.value = 1
  getMovies()
}

// 函数说明：处理「handleMovieFilterChange」相关逻辑。
const handleMovieFilterChange = () => {
  moviePage.value = 1
  getMovies()
}

// 函数说明：处理「getDashboardStats」相关逻辑。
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

// 函数说明：处理「getMovies」相关逻辑。
const getMovies = async () => {
  tableLoading.value = true
  try {
    const res = await request.get('/admin/movies', {
      params: {
        page: moviePage.value,
        page_size: moviePageSize.value,
        keyword: movieSearchKeyword.value,
        genre: movieGenreFilter.value,
        year: movieYearFilter.value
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

// 函数说明：处理「showAddMovieDialog」相关逻辑。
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

// 函数说明：处理「submitMovieForm」相关逻辑。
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

// 函数说明：处理「getMovieFilterOptions」相关逻辑。
const getMovieFilterOptions = async () => {
  try {
    const res = await request.get('/admin/movie/filter-options')
    if (res.code === 200) {
      movieFilterOptions.value = {
        genres: res.data?.genres || [],
        years: res.data?.years || []
      }
    }
  } catch (error) {
    console.error('获取电影筛选项失败', error)
  }
}

const sourceTypeLabel = type => {
  const map = {
    watch: '播放页',
    search: '搜索页',
    homepage: '官网'
  }
  return map[type] || '搜索页'
}

const createEmptyWatchSourceForm = movieId => ({
  id: null,
  movie_id: movieId,
  platform_name: '',
  platform_url: '',
  source_type: 'search',
  note: '',
  sort_order: 0,
  status: 1
})

const showWatchSourceDialog = row => {
  selectedWatchMovie.value = row
  watchSourceDialogVisible.value = true
  watchSourceFormVisible.value = false
  watchSourceForm.value = createEmptyWatchSourceForm(row.movie_id)
  getWatchSources()
}

// 函数说明：处理「getWatchSources」相关逻辑。
const getWatchSources = async () => {
  if (!selectedWatchMovie.value?.movie_id) return
  watchSourceLoading.value = true
  try {
    const res = await request.get(`/admin/movie/${selectedWatchMovie.value.movie_id}/watch-sources`)
    if (res.code === 200) {
      watchSources.value = res.data || []
    } else {
      ElMessage.error(res.msg || '获取观看来源失败')
    }
  } catch (error) {
    console.error('获取观看来源失败', error)
    ElMessage.error('获取观看来源失败')
  } finally {
    watchSourceLoading.value = false
  }
}

// 函数说明：处理「showAddWatchSourceForm」相关逻辑。
const showAddWatchSourceForm = () => {
  if (!selectedWatchMovie.value?.movie_id) return
  isEditWatchSource.value = false
  watchSourceForm.value = createEmptyWatchSourceForm(selectedWatchMovie.value.movie_id)
  watchSourceFormVisible.value = true
}

const showEditWatchSourceForm = row => {
  isEditWatchSource.value = true
  watchSourceForm.value = { ...row }
  watchSourceFormVisible.value = true
}

// 函数说明：处理「submitWatchSourceForm」相关逻辑。
const submitWatchSourceForm = async () => {
  if (!watchSourceForm.value.platform_name.trim()) {
    ElMessage.warning('请输入平台名称')
    return
  }
  if (!watchSourceForm.value.platform_url.trim()) {
    ElMessage.warning('请输入平台链接')
    return
  }

  try {
    const res = await request.post('/admin/movie/watch-source', watchSourceForm.value)
    if (res.code === 200) {
      ElMessage.success(res.msg || '保存成功')
      watchSourceFormVisible.value = false
      getWatchSources()
    } else {
      ElMessage.error(res.msg || '保存失败')
    }
  } catch (error) {
    console.error('保存观看来源失败', error)
    ElMessage.error('保存观看来源失败')
  }
}

const deleteWatchSource = async row => {
  try {
    await ElMessageBox.confirm(`确定要删除 “${row.platform_name}” 的观看来源吗？`, '提示', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const res = await request.delete(`/admin/movie/watch-source/${row.id}`)
    if (res.code === 200) {
      ElMessage.success('删除成功')
      getWatchSources()
    } else {
      ElMessage.error(res.msg || '删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除观看来源失败', error)
      ElMessage.error('删除失败')
    }
  }
}

// 函数说明：处理「handleUserSearch」相关逻辑。
const handleUserSearch = () => {
  userPage.value = 1
  getUsers()
}

// 函数说明：处理「handleUserFilterChange」相关逻辑。
const handleUserFilterChange = () => {
  userPage.value = 1
  getUsers()
}

// 函数说明：处理「getUsers」相关逻辑。
const getUsers = async () => {
  tableLoading.value = true
  try {
    const params = {
      page: userPage.value,
      page_size: userPageSize.value,
      keyword: userSearchKeyword.value
    }

    if (userRoleFilter.value !== 'all') {
      params.role = userRoleFilter.value
    }

    if (userStatusFilter.value !== 'all') {
      params.status = userStatusFilter.value
    }

    const res = await request.get('/admin/users', {
      params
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

// 函数说明：处理「getComments」相关逻辑。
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

// 函数说明：处理「handleCommentFilterChange」相关逻辑。
const handleCommentFilterChange = () => {
  commentPage.value = 1
  getComments()
}

// 函数说明：处理「approvePendingComments」相关逻辑。
const approvePendingComments = async () => {
  try {
    await ElMessageBox.confirm('确定要通过所有待审核评论吗？', '全部通过', {
      confirmButtonText: '确定通过',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const res = await request.post('/admin/comments/approve-pending')
    if (res.code === 200) {
      const count = res.data?.affected_count || 0
      ElMessage.success(count > 0 ? `已通过 ${count} 条待审核评论` : '当前没有待审核评论')
      commentPage.value = 1
      getComments()
      getDashboardStats()
    } else {
      ElMessage.error(res.msg || '操作失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('批量通过评论失败', error)
      ElMessage.error('操作失败')
    }
  }
}

// 函数说明：处理「updateCommentStatus」相关逻辑。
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

// 函数说明：处理「handleLogout」相关逻辑。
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
  getMovieFilterOptions()
})
</script>

<style scoped>
.admin-page,
.admin-page * {
  box-sizing: border-box;
}

.admin-shell {
  display: grid;
  grid-template-columns: 238px minmax(0, 1fr);
  gap: 18px;
  margin-top: 18px;
  width: 100%;
  min-width: 0;
}

.admin-nav {
  display: grid;
  align-content: start;
  gap: 14px;
  padding: 18px;
  position: sticky;
  top: 18px;
  min-width: 0;
}

.admin-nav__copy {
  display: grid;
  gap: 6px;
}

.admin-nav__copy h2 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 22px;
  color: var(--color-primary-strong);
}

.admin-nav__copy p {
  margin: 0;
  color: var(--color-text-soft);
  font-size: 13px;
  line-height: 1.55;
}

.admin-menu {
  display: grid;
  gap: 6px;
}

.admin-menu__item {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 42px;
  padding: 0 12px;
  border: 1px solid transparent;
  border-radius: 12px;
  background: transparent;
  color: var(--color-text-soft);
  font-weight: 600;
  text-align: left;
  cursor: pointer;
  transition: background 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}

.admin-menu__icon {
  font-size: 16px;
}

.admin-menu__item:hover {
  background: rgba(16, 47, 54, 0.05);
  color: var(--color-primary-strong);
}

.admin-menu__item--active {
  background: var(--color-primary-soft);
  border-color: rgba(22, 107, 117, 0.2);
  color: var(--color-primary-strong);
}

.admin-main {
  display: grid;
  gap: 16px;
  width: 100%;
  min-width: 0;
}

.dashboard-header {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(320px, 0.95fr);
  gap: 16px;
  padding: 22px;
  width: 100%;
  min-width: 0;
}

.dashboard-header__copy {
  display: grid;
  gap: 8px;
  align-content: center;
}

.dashboard-header__copy h2 {
  margin: 0;
  font-family: var(--font-display);
  font-size: clamp(24px, 2.4vw, 32px);
  line-height: 1.2;
  color: var(--color-primary-strong);
}

.dashboard-header__copy p {
  margin: 0;
  color: var(--color-text-soft);
}

.dashboard-header__meta {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.summary-item {
  display: grid;
  gap: 8px;
  padding: 12px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.76);
  border: 1px solid rgba(16, 47, 54, 0.08);
}

.summary-item span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.summary-item strong {
  font-family: var(--font-display);
  font-size: 22px;
  color: var(--color-primary-strong);
}

.dashboard-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  width: 100%;
  min-width: 0;
}

.admin-section {
  padding: 20px;
  width: 100%;
  min-width: 0;
}

.admin-section--compact {
  padding-top: 18px;
}

.admin-page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.admin-page-header--compact {
  margin-bottom: 10px;
}

.admin-page-header__copy {
  display: grid;
  gap: 4px;
}

.admin-page-header__copy h2 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 28px;
  line-height: 1.22;
  color: var(--color-primary-strong);
}

.admin-page-header__copy p {
  margin: 0;
  color: var(--color-text-soft);
  font-size: 14px;
}

.bar-chart,
.genre-bars {
  display: grid;
  gap: 12px;
}

.bar-chart__item,
.genre-bars__item {
  display: grid;
  gap: 8px;
}

.bar-chart__copy,
.genre-bars__copy {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.bar-chart__copy strong,
.genre-bars__copy strong {
  font-size: 14px;
}

.bar-chart__copy span,
.genre-bars__copy span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.bar-chart__bars {
  display: grid;
  gap: 8px;
}

.bar-row {
  display: grid;
  grid-template-columns: 62px minmax(0, 1fr) auto;
  align-items: center;
  gap: 10px;
}

.bar-row span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.bar-track {
  height: 8px;
  border-radius: 999px;
  background: rgba(18, 52, 59, 0.08);
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: inherit;
}

.bar-fill--primary {
  background: linear-gradient(90deg, rgba(22, 107, 117, 0.95), rgba(16, 78, 86, 0.9));
}

.bar-fill--secondary {
  background: linear-gradient(90deg, rgba(89, 117, 130, 0.9), rgba(58, 89, 101, 0.88));
}

.bar-fill--accent {
  background: linear-gradient(90deg, rgba(207, 124, 52, 0.95), rgba(178, 92, 32, 0.9));
}

.chart-empty {
  padding: 18px;
  border-radius: 12px;
  background: rgba(248, 251, 252, 0.8);
  color: var(--color-text-faint);
  font-size: 13px;
}

.admin-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 12px;
  width: 100%;
  min-width: 0;
}

.toolbar__search {
  width: min(360px, 100%);
  min-width: 0;
}

.toolbar__select {
  width: 142px;
  min-width: 0;
}

.toolbar__select--genre {
  width: 156px;
}

.toolbar__select--year {
  width: 132px;
}

.admin-toolbar__actions {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.table-wrapper {
  width: 100%;
  min-width: 0;
  overflow-x: auto;
  overflow-y: hidden;
}

.table-wrapper--movies :deep(.el-table) {
  min-width: 1100px;
}

.table-wrapper--users :deep(.el-table) {
  min-width: 920px;
}

.table-wrapper--comments :deep(.el-table) {
  min-width: 1080px;
}

.table-wrapper--watch-sources :deep(.el-table) {
  min-width: 860px;
}

.admin-table {
  --el-table-border-color: rgba(16, 47, 54, 0.08);
  --el-table-header-bg-color: rgba(245, 248, 250, 0.88);
  --el-table-row-hover-bg-color: rgba(22, 107, 117, 0.05);
  width: 100%;
  min-width: 0;
}

.admin-table :deep(.el-table__cell) {
  padding-top: 9px;
  padding-bottom: 9px;
  min-width: 0;
}

.admin-table :deep(.el-table__header .cell) {
  font-weight: 700;
  color: var(--color-primary-strong);
}

.admin-table :deep(.cell) {
  min-width: 0;
}

.admin-table :deep(.el-button + .el-button) {
  margin-left: 6px;
}

.comment-content-cell {
  margin: 0;
  min-width: 0;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  word-break: break-word;
  line-height: 1.45;
}

:deep(.status-tag) {
  border: 0;
  border-radius: 999px;
  font-weight: 600;
  min-height: 24px;
  padding: 0 10px;
}

:deep(.status-tag--primary) {
  color: var(--color-primary);
  background: rgba(22, 107, 117, 0.12);
}

:deep(.status-tag--secondary) {
  color: #436876;
  background: rgba(58, 89, 101, 0.14);
}

:deep(.status-tag--success) {
  color: var(--color-success);
  background: rgba(47, 143, 91, 0.14);
}

:deep(.status-tag--pending) {
  color: var(--color-warning);
  background: rgba(204, 122, 0, 0.16);
}

:deep(.status-tag--muted) {
  color: #6b7787;
  background: rgba(95, 109, 125, 0.16);
}

.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 16px;
}

.watch-source-admin {
  display: grid;
  gap: 16px;
}

.watch-source-admin__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px;
  border-radius: 16px;
  background: rgba(247, 251, 251, 0.86);
}

.watch-source-admin__head strong {
  display: block;
  margin-bottom: 4px;
  color: var(--color-primary-strong);
  font-size: 16px;
}

.watch-source-admin__head span {
  color: var(--color-text-soft);
  font-size: 13px;
}

.watch-source-form-card {
  display: grid;
  gap: 12px;
  padding: 16px;
  border: 1px solid rgba(22, 107, 117, 0.12);
  border-radius: 18px;
  background: rgba(247, 251, 251, 0.88);
}

.watch-source-form-card__title {
  color: var(--color-primary-strong);
  font-weight: 700;
}

.watch-source-form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.watch-source-form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

@media (max-width: 1180px) {
  .admin-shell {
    grid-template-columns: 1fr;
  }

  .admin-nav {
    position: static;
  }

  .admin-menu {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}

@media (max-width: 1080px) {
  .dashboard-header {
    grid-template-columns: 1fr;
  }

  .dashboard-grid {
    grid-template-columns: 1fr;
  }

  .dashboard-header__meta {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .table-wrapper--movies :deep(.el-table),
  .table-wrapper--users :deep(.el-table),
  .table-wrapper--comments :deep(.el-table) {
    min-width: 1000px;
  }
}

@media (max-width: 767px) {
  .admin-menu {
    grid-template-columns: 1fr 1fr;
  }

  .dashboard-header__meta {
    grid-template-columns: 1fr;
  }

  .admin-page-header__copy h2 {
    font-size: 24px;
  }

  .toolbar__search,
  .toolbar__select {
    width: 100%;
  }

  .admin-toolbar__actions {
    margin-left: 0;
    width: 100%;
  }

  .admin-toolbar__actions .el-button {
    flex: 1;
  }

  .watch-source-admin__head,
  .watch-source-form-actions {
    align-items: stretch;
    flex-direction: column;
  }

  .watch-source-form-grid {
    grid-template-columns: 1fr;
  }
}
</style>
