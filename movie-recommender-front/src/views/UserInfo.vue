<template>
  <div class="user-info-container">
    <el-card class="info-card">
      <!-- 卡片头部：标题 + 返回按钮 -->
      <template #header>
        <div class="card-header">
          <span>个人信息</span>
          <el-button type="primary" @click="goBackHome" size="small">返回主页</el-button>
        </div>
      </template>

      <!-- 信息展示 -->
      <el-descriptions :column="1" border>
        <el-descriptions-item label="用户ID">{{ userInfo.user_id }}</el-descriptions-item>
        <el-descriptions-item label="账号">{{ userInfo.username }}</el-descriptions-item>
        <el-descriptions-item label="昵称">
          <span>{{ userInfo.nickname }}</span>
          <el-button type="text" @click="showEditNicknameDialog" size="small">修改</el-button>
        </el-descriptions-item>
        <el-descriptions-item label="注册时间">{{ userInfo.create_time || '暂无' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <!-- 修改昵称弹窗 -->
    <el-dialog
      v-model="nicknameDialogVisible"
      title="修改昵称"
      width="400px"
      :show-close="false"
    >
      <el-form
        ref="nicknameFormRef"
        :model="nicknameForm"
        :rules="nicknameRules"
        label-width="80px"
      >
        <el-form-item label="新昵称" prop="nickname">
          <el-input
            v-model="nicknameForm.nickname"
            placeholder="请输入新昵称（1-20个字符）"
            clearable
          ></el-input>
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="nicknameDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="handleUpdateNickname">确认修改</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import request from '../utils/request'

const router = useRouter()
const userInfo = ref({})

// 修改昵称相关变量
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

// 页面加载时获取用户信息
onMounted(() => {
  const user = localStorage.getItem('userInfo')
  if (!user) {
    ElMessage.error('请先登录')
    router.push('/login')
    return
  }
  userInfo.value = JSON.parse(user)
})

// 返回主页
const goBackHome = () => {
  router.push('/home')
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
    ElMessage.error('修改昵称失败，请检查后端服务')
    console.error(error)
  }
}
</script>

<style scoped>
/* 容器：让卡片水平居中，和主页背景一致 */
.user-info-container {
  padding: 40px 20px;
  background: #f5f7fa;
  min-height: calc(100vh - 60px);
  display: flex;
  justify-content: center;
  align-items: flex-start;
}

/* 信息卡片：限制最大宽度，保持美观 */
.info-card {
  width: 100%;
  max-width: 600px;
}

/* 卡片头部：标题和返回按钮左右分布 */
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>