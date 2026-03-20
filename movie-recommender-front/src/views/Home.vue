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
      <!-- 自定义头部：左边标题，右边跳过按钮 -->
      <template #header>
        <div class="dialog-header">
          <span class="dialog-title">设置你的专属昵称</span>
          <span class="skip-btn" @click="handleSkip">跳过</span>
        </div>
      </template>

      <el-form
        ref="nicknameFormRef"
        :model="nicknameForm"
        :rules="nicknameRules"
        label-width="80px"
      >
        <el-form-item label="新昵称" prop="nickname">
          <el-input
            v-model="nicknameForm.nickname"
            placeholder="请输入你的昵称（1-20个字符）"
            clearable
          ></el-input>
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button type="primary" @click="handleUpdateNickname">确认设置</el-button>
        </span>
      </template>
    </el-dialog>

    <el-container>
      <el-header class="header">
        <h2>电影推荐系统</h2>
        <div class="user-info">
          <span
            style="cursor: pointer; color: #fff; text-decoration: underline;"
            @click="goToUserInfo"
          >
            欢迎你，{{ userInfo.nickname || userInfo.username }}
          </span>
          <el-button
            type="danger"
            @click="handleLogout"
            style="margin-left: 20px"
          >
            退出登录
          </el-button>
        </div>
      </el-header>
      <el-main class="main">
        <el-card class="card">
          <template #header>
            <span>电影列表</span>
            <el-button
              type="primary"
              @click="goToRecommend"
              style="float: right"
            >
              查看我的个性化推荐
            </el-button>
          </template>
          <el-table :data="movieList" border stripe>
            <el-table-column prop="movie_id" label="电影ID" width="100"></el-table-column>
            <el-table-column prop="title" label="电影名称"></el-table-column>
            <el-table-column prop="genres" label="电影类型" width="220"></el-table-column>
            <el-table-column prop="release_date" label="上映年份" width="120"></el-table-column>
          </el-table>
          <el-pagination
            v-model:current-page="page"
            v-model:page-size="pageSize"
            :total="total"
            @current-change="getMovieList"
            style="margin-top: 20px; text-align: right"
          ></el-pagination>
        </el-card>
      </el-main>
    </el-container>
  </div>
</template>

<script setup>
import { ref, onMounted, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import request from '../utils/request'

// 路由实例
const router = useRouter()

// 页面核心数据
const userInfo = ref({})
const movieList = ref([])
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)

// =========================
// 昵称修改弹窗相关
// =========================
const nicknameDialogVisible = ref(false)
const nicknameFormRef = ref(null)
const nicknameForm = reactive({
  nickname: ''
})
const nicknameRules = reactive({
  nickname: [
    { required: true, message: '请输入昵称', trigger: 'blur' },
    { min: 1, max: 20, message: '昵称长度在1-20个字符', trigger: 'blur' }
  ]
})

// =========================
// 核心方法
// =========================
// 退出登录
const handleLogout = () => {
  localStorage.removeItem('userInfo')
  ElMessage.success('退出登录成功')
  router.push('/login')
}

// 跳转到推荐页
const goToRecommend = () => {
  router.push('/recommend')
}

// 新增：跳转到用户信息页
const goToUserInfo = () => {
  router.push('/user-info')
}

// 跳过昵称修改
const handleSkip = () => {
  nicknameDialogVisible.value = false
  ElMessage.info('已跳过，你可以随时在个人中心修改昵称')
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
    ElMessage.error('修改昵称失败，请检查后端服务')
    console.error(error)
  }
}

// 获取电影列表
const getMovieList = async () => {
  try {
    const res = await request.get('/movie/list', {
      params: { page: page.value, page_size: pageSize.value }
    })
    if (res.code === 200) {
      movieList.value = res.data.list
      total.value = res.data.total
    }
  } catch (error) {
    ElMessage.error('获取电影列表失败')
    console.error(error)
  }
}

// =========================
// 页面初始化
// =========================
onMounted(() => {
  // 校验登录状态
  const user = localStorage.getItem('userInfo')
  if (!user) {
    ElMessage.error('请先登录')
    router.push('/login')
    return
  }

  // 加载用户信息
  userInfo.value = JSON.parse(user)

  // 新用户弹出昵称修改弹窗
  if (userInfo.value.nickname === '新用户') {
    nicknameDialogVisible.value = true
  }

  // 加载电影列表
  getMovieList()
})
</script>

<style scoped>
/* 弹窗头部样式 */
.dialog-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}
.dialog-title {
  font-size: 16px;
  font-weight: 500;
  color: #303133;
}
.skip-btn {
  color: #909399;
  cursor: pointer;
  font-size: 14px;
  transition: color 0.2s;
}
.skip-btn:hover {
  color: #606266;
}

/* 页面布局样式 */
.header {
  background: #409eff;
  color: #fff;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;
}
.user-info {
  display: flex;
  align-items: center;
}
.main {
  padding: 20px;
  background: #f5f7fa;
  min-height: calc(100vh - 60px);
}
</style>