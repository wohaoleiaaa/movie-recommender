<!-- 文件说明：前端页面组件：UserInfo 页面，负责对应业务页面的展示与交互。 -->
<template>
  <div class="user-info-page">
    <PageContainer>
      <AppHeader
        :user="userInfo"
        active-path="/user-info"
        title="电影推荐"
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
          <div class="profile-sidebar-actions">
            <el-button class="profile-quick-link" plain @click="showPasswordDialog">修改密码</el-button>
          </div>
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
              title="偏好设置"
              subtitle="这里保存的是你主动选择的长期偏好，会在冷启动、内容推荐和混合推荐中作为轻量加权使用。"
            />

            <PreferenceEditor
              v-model="preferenceForm"
              :genre-options="genreOptions"
              :era-rule="preferenceForm.era_rule"
              :disabled="preferenceSaving"
            />

            <div class="preference-actions">
              <el-button type="primary" :loading="preferenceSaving" @click="savePreferenceSettings">
                保存偏好设置
              </el-button>
            </div>
          </section>

          <section class="surface-panel section-shell">
            <SectionHeader title="行为概览" />

            <div class="stats-grid">
              <StatsCard title="评分" :value="stats.rating_count || 0" hint="帮助系统判断你的长期口味" tone="primary">
                <template #icon>评分</template>
              </StatsCard>
              <StatsCard title="收藏" :value="stats.favorite_count || 0" hint="代表你明确喜欢的内容" tone="secondary">
                <template #icon>收藏</template>
              </StatsCard>
              <StatsCard title="评论" :value="stats.comment_count || 0" hint="补充你的主观反馈" tone="accent">
                <template #icon>评论</template>
              </StatsCard>
              <StatsCard title="浏览" :value="stats.history_count || 0" hint="反映你最近关注的方向" tone="success">
                <template #icon>浏览</template>
              </StatsCard>
            </div>
          </section>

          <section class="surface-panel section-shell">
            <SectionHeader title="我的记录" />

            <el-tabs v-model="activeTab" @tab-change="handleTabChange">
              <el-tab-pane label="评分记录" name="ratings">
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
                  mark="评"
                  title="还没有评分记录"
                  description="给几部看过的电影打分，系统就能更快锁定你的口味。"
                  action-text="去首页评分"
                  @action="router.push('/home')"
                />
                <div v-if="ratingTotal > 10" class="pagination-wrap">
                  <el-pagination
                    v-model:current-page="ratingPage"
                    :total="ratingTotal"
                    :page-size="10"
                    layout="prev, pager, next, jumper"
                    @current-change="handleRatingPageChange"
                  />
                </div>
              </el-tab-pane>

              <el-tab-pane label="收藏电影" name="favorites">
                <div v-if="favorites.length" class="list-stack">
                  <MediaListItem
                    v-for="item in favorites"
                    :key="`favorite-${item.movie_id}`"
                    :item="item"
                    type="favorite"
                    :meta-time="formatTime(item.favorite_time)"
                    @select="goToMovie(item.movie_id)"
                  />
                </div>
                <EmptyState
                  v-else
                  mark="藏"
                  title="还没有收藏电影"
                  description="收藏会告诉系统哪些电影是你明确偏好的内容。"
                  action-text="去首页挑电影"
                  @action="router.push('/home')"
                />
                <div v-if="favoriteTotal > 10" class="pagination-wrap">
                  <el-pagination
                    v-model:current-page="favoritePage"
                    :total="favoriteTotal"
                    :page-size="10"
                    layout="prev, pager, next, jumper"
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
                  mark="览"
                  title="暂无浏览历史"
                  description="浏览轨迹会帮助系统识别你最近在关注哪些题材。"
                  action-text="去首页浏览"
                  @action="router.push('/home')"
                />
                <div v-if="historyTotal > 10" class="pagination-wrap">
                  <el-pagination
                    v-model:current-page="historyPage"
                    :total="historyTotal"
                    :page-size="10"
                    layout="prev, pager, next, jumper"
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
          <el-input v-model="editForm.email" placeholder="请输入邮箱（可选）" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitEdit">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="passwordDialogVisible" title="修改密码" width="460px">
      <el-form :model="passwordForm" label-width="96px">
        <el-form-item label="当前密码">
          <el-input
            v-model="passwordForm.old_password"
            type="password"
            show-password
            placeholder="请输入当前密码"
            autocomplete="current-password"
          />
        </el-form-item>
        <el-form-item label="新密码">
          <el-input
            v-model="passwordForm.new_password"
            type="password"
            show-password
            placeholder="至少 6 位"
            autocomplete="new-password"
          />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input
            v-model="passwordForm.confirm_password"
            type="password"
            show-password
            placeholder="请再次输入新密码"
            autocomplete="new-password"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="passwordDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="passwordSubmitting" @click="submitPasswordChange">保存密码</el-button>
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
import PreferenceEditor from '../components/preference/PreferenceEditor.vue'
import MediaListItem from '../components/profile/MediaListItem.vue'
import PreferenceInsight from '../components/profile/PreferenceInsight.vue'
import ProfileSummary from '../components/profile/ProfileSummary.vue'
import request from '../utils/request'
import { loadUserInfo } from '../utils/auth'
import { DEFAULT_PREFERENCE, getUserPreference, saveUserPreference } from '../utils/preference'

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
const genreOptions = ref([])
const preferenceForm = ref({ ...DEFAULT_PREFERENCE })
const preferenceSaving = ref(false)
const editDialogVisible = ref(false)
const passwordDialogVisible = ref(false)
const passwordSubmitting = ref(false)
const editForm = ref({
  nickname: '',
  email: ''
})
const passwordForm = ref({
  old_password: '',
  new_password: '',
  confirm_password: ''
})
const MIN_PASSWORD_LENGTH = 6
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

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

  return sorted.length ? sorted : ['待建立偏好']
})

const signalTotal = computed(
  () => (stats.value.rating_count || 0) + (stats.value.favorite_count || 0) + (stats.value.history_count || 0)
)

const activityLevel = computed(() => {
  if (signalTotal.value >= 25) return '偏好稳定'
  if (signalTotal.value >= 10) return '偏好成型中'
  return '偏好待补充'
})

const activityHint = computed(() => {
  if (signalTotal.value >= 25) return '推荐会更贴近你的口味。'
  if (signalTotal.value >= 10) return '继续评分和收藏，会让推荐更准确。'
  return '先评分和收藏几部电影，推荐会更快稳定。'
})

const preferenceSummary = computed(() => {
  const genres = topGenres.value.filter(item => item !== '待建立偏好')
  if (!genres.length) {
    return '你的行为偏好还在建立中，先从评分和收藏开始。'
  }

  return `你最近更关注 ${genres.join('、')} 等题材。`
})

const profileTags = computed(() => {
  const tags = []
  tags.push(activityLevel.value)

  if ((stats.value.rating_count || 0) >= 5) tags.push('评分反馈积极')
  if ((stats.value.favorite_count || 0) >= 3) tags.push('收藏偏好明确')
  if (topGenres.value[0] && topGenres.value[0] !== '待建立偏好') tags.push(`偏好 ${topGenres.value[0]}`)

  return tags
})

const formatTime = value => {
  if (!value) return '未知'
  return String(value).replace('T', ' ').slice(0, 19)
}

const goToMovie = movieId => {
  router.push(`/movie/${movieId}`)
}

// 函数说明：处理「getStats」相关逻辑。
const getStats = async () => {
  const res = await request.get('/user/stats')
  if (res.code === 200) {
    stats.value = res.data || {}
  }
}

// 函数说明：处理「getRatings」相关逻辑。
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

// 函数说明：处理「getFavorites」相关逻辑。
const getFavorites = async () => {
  const res = await request.get('/interact/favorites', {
    params: {
      page: favoritePage.value,
      page_size: 10
    }
  })
  if (res.code === 200) {
    favorites.value = res.data.list || []
    favoriteTotal.value = res.data.total || 0
  }
}

// 函数说明：处理「getHistories」相关逻辑。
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

// 函数说明：处理「getGenreOptions」相关逻辑。
const getGenreOptions = async () => {
  try {
    const res = await request.get('/movie/genres')
    if (res.code === 200) {
      genreOptions.value = res.data || []
    }
  } catch (error) {
    console.error('获取电影类型失败', error)
  }
}

// 函数说明：处理「getPreferenceSettings」相关逻辑。
const getPreferenceSettings = async () => {
  try {
    preferenceForm.value = await getUserPreference()
  } catch (error) {
    console.error('获取用户偏好失败', error)
    preferenceForm.value = { ...DEFAULT_PREFERENCE }
  }
}

// 函数说明：处理「savePreferenceSettings」相关逻辑。
const savePreferenceSettings = async () => {
  preferenceSaving.value = true
  try {
    const savedPreference = await saveUserPreference({
      ...preferenceForm.value,
      onboarding_completed: 1
    })
    preferenceForm.value = savedPreference
    ElMessage.success('偏好设置已保存')
  } catch (error) {
    console.error('保存用户偏好失败', error)
    ElMessage.error(error.message || '保存偏好失败')
  } finally {
    preferenceSaving.value = false
  }
}

// 函数说明：处理「showEditDialog」相关逻辑。
const showEditDialog = () => {
  editForm.value.nickname = userInfo.value.nickname || ''
  editForm.value.email = userInfo.value.email || ''
  editDialogVisible.value = true
}

const resetPasswordForm = () => {
  passwordForm.value.old_password = ''
  passwordForm.value.new_password = ''
  passwordForm.value.confirm_password = ''
}

const showPasswordDialog = () => {
  resetPasswordForm()
  passwordDialogVisible.value = true
}

// 函数说明：处理「submitEdit」相关逻辑。
const submitEdit = async () => {
  const nickname = (editForm.value.nickname || '').trim()
  const email = (editForm.value.email || '').trim()
  if (!nickname) {
    ElMessage.error('昵称不能为空')
    return
  }
  if (email && !EMAIL_PATTERN.test(email)) {
    ElMessage.error('邮箱格式不正确')
    return
  }

  try {
    const res = await request.post('/user/update-nickname', {
      nickname,
      email: email || null
    })

    if (res.code === 200) {
      const updatedUser = {
        ...userInfo.value,
        nickname: res.data?.nickname ?? nickname,
        email: res.data?.email ?? (email || null)
      }
      localStorage.setItem('userInfo', JSON.stringify(updatedUser))
      userInfo.value = updatedUser
      editDialogVisible.value = false
      ElMessage.success('资料更新成功')
    } else {
      ElMessage.error(res.msg || '更新失败')
    }
  } catch (error) {
    console.error('更新昵称失败', error)
    ElMessage.error('更新失败')
  }
}

const submitPasswordChange = async () => {
  const oldPassword = passwordForm.value.old_password
  const newPassword = passwordForm.value.new_password
  const confirmPassword = passwordForm.value.confirm_password

  if (!oldPassword || !newPassword || !confirmPassword) {
    ElMessage.error('请完整填写密码信息')
    return
  }
  if (newPassword.length < MIN_PASSWORD_LENGTH) {
    ElMessage.error(`新密码长度至少 ${MIN_PASSWORD_LENGTH} 位`)
    return
  }
  if (newPassword === oldPassword) {
    ElMessage.error('新密码不能和旧密码相同')
    return
  }
  if (newPassword !== confirmPassword) {
    ElMessage.error('两次输入的新密码不一致')
    return
  }

  passwordSubmitting.value = true
  try {
    const res = await request.post('/user/change-password', {
      old_password: oldPassword,
      new_password: newPassword
    })
    if (res.code === 200) {
      ElMessage.success(res.msg || '密码修改成功')
      passwordDialogVisible.value = false
      resetPasswordForm()
    } else {
      ElMessage.error(res.msg || '密码修改失败')
    }
  } catch (error) {
    console.error('修改密码失败', error)
    ElMessage.error(error?.response?.data?.msg || '修改密码失败')
  } finally {
    passwordSubmitting.value = false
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
  loading.value = true

  Promise.all([
    getStats(),
    getRatings(),
    getFavorites(),
    getHistories(),
    getGenreOptions(),
    getPreferenceSettings()
  ])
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
  grid-template-columns: 288px minmax(0, 1fr);
  gap: 14px;
  margin-top: 16px;
}

.profile-sidebar,
.profile-main {
  display: grid;
  gap: 14px;
  align-content: start;
}

.profile-sidebar-actions {
  display: grid;
  gap: 10px;
}

.profile-quick-link {
  justify-self: stretch;
}

.preference-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 18px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.stats-grid :deep(.stats-card) {
  padding: 14px;
  border-radius: 12px;
  box-shadow: none;
  background: rgba(255, 255, 255, 0.78);
}

.stats-grid :deep(.stats-card__icon) {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  font-size: 12px;
}

.stats-grid :deep(.stats-card__copy) {
  gap: 2px;
}

.stats-grid :deep(.stats-card__copy strong) {
  font-size: 22px;
}

.list-stack {
  display: grid;
  gap: 8px;
}

.profile-main :deep(.el-tabs__header) {
  margin-bottom: 10px;
}

.profile-main :deep(.el-tabs__item) {
  height: 36px;
  line-height: 36px;
  padding: 0 14px;
  font-weight: 600;
}

.profile-main :deep(.el-tabs__item.is-active) {
  color: var(--color-primary-strong);
}

.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 16px;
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
}

@media (max-width: 920px) {
  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }

  .preference-actions {
    justify-content: stretch;
  }

  .preference-actions .el-button {
    width: 100%;
  }
}
</style>
