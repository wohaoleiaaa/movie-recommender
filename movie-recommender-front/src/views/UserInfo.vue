<template>
  <div class="user-info-page">
    <PageContainer>
      <AppHeader
        :user="userInfo"
        active-path="/user-info"
        title="Movie Recommender"
        subtitle="我的"
        @logout="handleLogout"
      />

      <div class="profile-layout" v-loading="loading">
        <aside class="profile-sidebar">
          <ProfileSummary
            :user="userInfo"
            :create-time="formatTime(userInfo.create_time)"
            :tags="profileTags"
            @edit="showEditDialog"
          />

          <section class="surface-panel section-shell">
            <SectionHeader
              eyebrow="Stats Snapshot"
              title="行为概览"
              subtitle="这些行为会直接影响推荐系统对你兴趣的判断。"
            />

            <div class="stats-grid">
              <StatsCard title="评分次数" :value="stats.rating_count || 0" hint="会优先影响个性化推荐" tone="primary">
                <template #icon>10</template>
              </StatsCard>
              <StatsCard title="收藏数量" :value="stats.favorite_count || 0" hint="代表强兴趣信号" tone="secondary">
                <template #icon>Fav</template>
              </StatsCard>
              <StatsCard title="评论数" :value="stats.comment_count || 0" hint="体现内容参与度" tone="accent">
                <template #icon>Txt</template>
              </StatsCard>
              <StatsCard title="浏览数" :value="stats.history_count || 0" hint="补充近期热度偏好" tone="success">
                <template #icon>Log</template>
              </StatsCard>
            </div>
          </section>
        </aside>

        <main class="profile-main">
          <PreferenceInsight
            :top-genres="topGenres"
            :summary="preferenceSummary"
            :activity-level="activityLevel"
            :activity-hint="activityHint"
          />

          <section class="surface-panel section-shell">
            <SectionHeader
              eyebrow="Behavior Stream"
              title="交互明细"
              subtitle="评分、收藏和浏览历史共同构成你的兴趣画像。评分展示已经统一为 10 分制。"
            />

            <el-tabs v-model="activeTab" @tab-change="handleTabChange">
              <el-tab-pane label="我的评分" name="ratings">
                <div v-if="ratings.length" class="list-stack">
                  <MediaListItem
                    v-for="item in ratings"
                    :key="`rating-${item.movie_id}`"
                    :item="item"
                    type="rating"
                    :meta-time="formatTime(item.rating_time)"
                    @select="goToMovie(item.movie_id)"
                  />
                </div>
                <EmptyState
                  v-else
                  mark="10"
                  title="还没有评分记录"
                  description="评分是最直接的偏好信号。先去给几部电影打分，推荐页会明显更贴近你的口味。"
                  action-text="去首页评分"
                  @action="router.push('/home')"
                />
                <div v-if="ratingTotal > 10" class="pagination-wrap">
                  <el-pagination
                    v-model:current-page="ratingPage"
                    :total="ratingTotal"
                    :page-size="10"
                    layout="prev, pager, next"
                    @current-change="handleRatingPageChange"
                  />
                </div>
              </el-tab-pane>

              <el-tab-pane label="我的收藏" name="favorites">
                <div v-if="favorites.length" class="movie-grid">
                  <MovieCard
                    v-for="movie in favorites"
                    :key="`favorite-${movie.movie_id}`"
                    :movie="movie"
                    badge="收藏电影"
                    reason="强兴趣信号"
                    @select="goToMovie(movie.movie_id)"
                  />
                </div>
                <EmptyState
                  v-else
                  mark="Fav"
                  title="还没有收藏电影"
                  description="收藏会告诉系统哪些电影是你明确想保留的内容，这会比单纯浏览更有权重。"
                  action-text="去首页挑电影"
                  @action="router.push('/home')"
                />
                <div v-if="favoriteTotal > 8" class="pagination-wrap">
                  <el-pagination
                    v-model:current-page="favoritePage"
                    :total="favoriteTotal"
                    :page-size="8"
                    layout="prev, pager, next"
                    @current-change="handleFavoritePageChange"
                  />
                </div>
              </el-tab-pane>

              <el-tab-pane label="浏览历史" name="history">
                <div v-if="histories.length" class="list-stack">
                  <MediaListItem
                    v-for="item in histories"
                    :key="`history-${item.movie_id}`"
                    :item="item"
                    type="history"
                    :meta-time="formatTime(item.last_view_time)"
                    @select="goToMovie(item.movie_id)"
                  />
                </div>
                <EmptyState
                  v-else
                  mark="Log"
                  title="暂无浏览历史"
                  description="浏览轨迹会帮助系统识别近期兴趣热度，是推荐冷启动时的重要补充。"
                  action-text="去首页浏览"
                  @action="router.push('/home')"
                />
                <div v-if="historyTotal > 10" class="pagination-wrap">
                  <el-pagination
                    v-model:current-page="historyPage"
                    :total="historyTotal"
                    :page-size="10"
                    layout="prev, pager, next"
                    @current-change="handleHistoryPageChange"
                  />
                </div>
              </el-tab-pane>
            </el-tabs>
          </section>
        </main>
      </div>
    </PageContainer>

    <el-dialog v-model="editDialogVisible" title="编辑昵称" width="460px">
      <el-form :model="editForm" label-width="90px">
        <el-form-item label="昵称">
          <el-input v-model="editForm.nickname" placeholder="请输入新的昵称" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input :model-value="userInfo.email || '未设置'" disabled />
          <div class="field-note">当前后端仅支持昵称修改，因此这里保留展示，不做虚假可编辑入口。</div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitEdit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
export default {
  name: 'UserInfoView'
}
</script>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AppHeader from '../components/layout/AppHeader.vue'
import PageContainer from '../components/layout/PageContainer.vue'
import EmptyState from '../components/common/EmptyState.vue'
import SectionHeader from '../components/common/SectionHeader.vue'
import StatsCard from '../components/common/StatsCard.vue'
import MovieCard from '../components/movie/MovieCard.vue'
import MediaListItem from '../components/profile/MediaListItem.vue'
import PreferenceInsight from '../components/profile/PreferenceInsight.vue'
import ProfileSummary from '../components/profile/ProfileSummary.vue'
import request from '../utils/request'
import { loadUserInfo } from '../utils/auth'

const router = useRouter()

const userInfo = ref({})
const loading = ref(true)
const activeTab = ref('ratings')
const stats = ref({})
const ratings = ref([])
const ratingPage = ref(1)
const ratingTotal = ref(0)
const favorites = ref([])
const favoritePage = ref(1)
const favoriteTotal = ref(0)
const histories = ref([])
const historyPage = ref(1)
const historyTotal = ref(0)
const editDialogVisible = ref(false)
const editForm = ref({
  nickname: ''
})

const allGenreItems = computed(() => {
  const weighted = []

  ratings.value.forEach(item => {
    const weight = Number(item.rating) >= 8 ? 3 : 2
    for (let i = 0; i < weight; i += 1) weighted.push(item)
  })
  favorites.value.forEach(item => weighted.push(item, item))
  histories.value.forEach(item => weighted.push(item))

  return weighted
})

const topGenres = computed(() => {
  const counter = new Map()
  allGenreItems.value.forEach(item => {
    if (!item.genres) return
    item.genres.split('|').forEach(genre => {
      counter.set(genre, (counter.get(genre) || 0) + 1)
    })
  })

  const sorted = [...counter.entries()]
    .sort((a, b) => b[1] - a[1])
    .slice(0, 4)
    .map(([genre]) => genre)

  return sorted.length ? sorted : ['待建立画像']
})

const signalTotal = computed(
  () => (stats.value.rating_count || 0) + (stats.value.favorite_count || 0) + (stats.value.history_count || 0)
)

const activityLevel = computed(() => {
  if (signalTotal.value >= 25) return '高活跃'
  if (signalTotal.value >= 10) return '稳定互动'
  return '冷启动阶段'
})

const activityHint = computed(() => {
  if (signalTotal.value >= 25) return '你的行为样本已经足够丰富，推荐页会更稳定地表现出个性化。'
  if (signalTotal.value >= 10) return '系统已经掌握了一部分口味特征，继续评分和收藏会让结果更精准。'
  return '当前还处在偏好积累阶段，建议先从首页多浏览并给电影打分。'
})

const preferenceSummary = computed(() => {
  const genres = topGenres.value.filter(item => item !== '待建立画像')
  if (!genres.length) {
    return '系统还没有足够的交互信号来建立稳定画像，目前会更多依赖热门内容和基础内容相似度。'
  }

  return `目前你的高频兴趣集中在 ${genres.join('、')} 等题材。评分、收藏和浏览记录已经开始共同塑造你的个性化片单。`
})

const profileTags = computed(() => {
  const tags = []
  tags.push(activityLevel.value)

  if ((stats.value.rating_count || 0) >= 5) tags.push('评分驱动型用户')
  if ((stats.value.favorite_count || 0) >= 3) tags.push('收藏表达明确')
  if (topGenres.value[0] && topGenres.value[0] !== '待建立画像') tags.push(`偏好 ${topGenres.value[0]}`)

  return tags
})

const formatTime = value => {
  if (!value) return '未知'
  return String(value).replace('T', ' ').slice(0, 19)
}

const goToMovie = movieId => {
  router.push(`/movie/${movieId}`)
}

const getStats = async () => {
  const res = await request.get('/user/stats')
  if (res.code === 200) {
    stats.value = res.data || {}
  }
}

const getRatings = async () => {
  const res = await request.get('/interact/ratings', {
    params: {
      page: ratingPage.value,
      page_size: 10
    }
  })
  if (res.code === 200) {
    ratings.value = res.data.list || []
    ratingTotal.value = res.data.total || 0
  }
}

const getFavorites = async () => {
  const res = await request.get('/interact/favorites', {
    params: {
      page: favoritePage.value,
      page_size: 8
    }
  })
  if (res.code === 200) {
    favorites.value = res.data.list || []
    favoriteTotal.value = res.data.total || 0
  }
}

const getHistories = async () => {
  const res = await request.get('/interact/history', {
    params: {
      page: historyPage.value,
      page_size: 10
    }
  })
  if (res.code === 200) {
    histories.value = res.data.list || []
    historyTotal.value = res.data.total || 0
  }
}

const showEditDialog = () => {
  editForm.value.nickname = userInfo.value.nickname || ''
  editDialogVisible.value = true
}

const submitEdit = async () => {
  try {
    const res = await request.post('/user/update-nickname', {
      nickname: editForm.value.nickname
    })

    if (res.code === 200) {
      const updatedUser = { ...userInfo.value, nickname: editForm.value.nickname }
      localStorage.setItem('userInfo', JSON.stringify(updatedUser))
      userInfo.value = updatedUser
      editDialogVisible.value = false
      ElMessage.success('昵称更新成功')
    } else {
      ElMessage.error(res.msg || '更新失败')
    }
  } catch (error) {
    console.error('更新昵称失败', error)
    ElMessage.error('更新失败')
  }
}

const handleTabChange = paneName => {
  if (paneName === 'favorites' && !favorites.value.length) {
    getFavorites().catch(error => {
      console.error('获取收藏失败', error)
      ElMessage.error('获取收藏失败')
    })
  }
  if (paneName === 'history' && !histories.value.length) {
    getHistories().catch(error => {
      console.error('获取历史失败', error)
      ElMessage.error('获取浏览历史失败')
    })
  }
}

const handleRatingPageChange = page => {
  ratingPage.value = page
  getRatings()
}

const handleFavoritePageChange = page => {
  favoritePage.value = page
  getFavorites()
}

const handleHistoryPageChange = page => {
  historyPage.value = page
  getHistories()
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
  loading.value = true

  Promise.all([getStats(), getRatings(), getFavorites(), getHistories()])
    .catch(error => {
      console.error('初始化用户中心失败', error)
      ElMessage.error('用户中心数据加载失败')
    })
    .finally(() => {
      loading.value = false
    })
})
</script>

<style scoped>
.profile-layout {
  display: grid;
  grid-template-columns: 360px minmax(0, 1fr);
  gap: 24px;
  margin-top: 24px;
}

.profile-sidebar,
.profile-main {
  display: grid;
  gap: 24px;
  align-content: start;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.list-stack {
  display: grid;
  gap: 16px;
}

.movie-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 22px;
}

.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 28px;
}

.field-note {
  margin-top: 8px;
  color: var(--color-text-faint);
  font-size: 12px;
  line-height: 1.6;
}

@media (max-width: 1280px) {
  .profile-layout {
    grid-template-columns: 1fr;
  }

  .movie-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 920px) {
  .movie-grid,
  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .movie-grid,
  .stats-grid {
    grid-template-columns: 1fr;
  }
}
</style>
