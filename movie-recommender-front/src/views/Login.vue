<!-- 文件说明：前端页面组件：Login 页面，负责对应业务页面的展示与交互。 -->
<template>
  <main class="login-page">
    <section class="brand-panel" aria-label="电影推荐">
      <h1>电影推荐</h1>
    </section>

    <section class="login-card" aria-label="登录注册表单">
      <div class="login-card__header">
        <h2>登录 / 注册</h2>
      </div>

      <el-form
        ref="loginFormRef"
        :model="loginForm"
        :rules="loginRules"
        label-position="top"
        class="login-form"
        status-icon
        @keyup.enter="handleLogin"
      >
        <el-form-item label="账号" prop="username">
          <el-input
            v-model="loginForm.username"
            :prefix-icon="User"
            placeholder="请输入账号"
            size="large"
            clearable
          />
        </el-form-item>

        <el-form-item label="密码" prop="password">
          <el-input
            v-model="loginForm.password"
            :prefix-icon="Lock"
            type="password"
            placeholder="请输入密码"
            size="large"
            show-password
            clearable
          />
        </el-form-item>

        <div class="form-actions">
          <el-button
            type="primary"
            size="large"
            :loading="loginLoading"
            :disabled="registerLoading"
            @click="handleLogin"
          >
            登录
          </el-button>
          <el-button
            plain
            size="large"
            :loading="registerLoading"
            :disabled="loginLoading"
            @click="handleRegister"
          >
            注册
          </el-button>
        </div>
      </el-form>
    </section>
  </main>
</template>

<script>
export default {
  name: 'LoginView'
}
</script>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, User } from '@element-plus/icons-vue'
import request from '../utils/request'

const router = useRouter()
const loginFormRef = ref(null)
const loginLoading = ref(false)
const registerLoading = ref(false)

const loginForm = reactive({
  username: '',
  password: ''
})

const loginRules = reactive({
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
})

// 函数说明：处理「validateForm」相关逻辑。
const validateForm = async () => {
  if (!loginFormRef.value) return false
  return loginFormRef.value.validate().catch(() => false)
}

// 函数说明：处理「handleLogin」相关逻辑。
const handleLogin = async () => {
  if (loginLoading.value || registerLoading.value) return

  const valid = await validateForm()
  if (!valid) {
    ElMessage.warning('请完善登录信息')
    return
  }

  loginLoading.value = true
  try {
    const res = await request.post('/user/login', loginForm)

    if (res.code === 200) {
      ElMessage.success('登录成功')
      localStorage.setItem('userInfo', JSON.stringify(res.data))
      router.push('/home')
    } else {
      ElMessage.error(res.msg)
    }
  } catch (error) {
    ElMessage.error('登录失败，请检查后端服务是否启动')
    console.error('登录报错详情:', error)
  } finally {
    loginLoading.value = false
  }
}

// 函数说明：处理「handleRegister」相关逻辑。
const handleRegister = async () => {
  if (loginLoading.value || registerLoading.value) return

  const valid = await validateForm()
  if (!valid) {
    ElMessage.warning('请完善注册信息')
    return
  }

  registerLoading.value = true
  try {
    const res = await request.post('/user/register', loginForm)

    if (res.code === 200) {
      ElMessage.success('注册成功，请登录')
    } else {
      ElMessage.error(res.msg)
    }
  } catch (error) {
    ElMessage.error('注册失败，请检查后端服务是否启动')
    console.error('注册报错详情:', error)
  } finally {
    registerLoading.value = false
  }
}
</script>

<style scoped>
.login-page {
  position: relative;
  min-height: 100vh;
  width: 100%;
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(360px, 440px);
  align-items: center;
  gap: clamp(28px, 6vw, 86px);
  padding: clamp(30px, 6vw, 72px);
  overflow: hidden;
  background:
    linear-gradient(115deg, rgba(13, 37, 43, 0.96) 0%, rgba(18, 52, 59, 0.94) 44%, rgba(242, 246, 248, 0.96) 44.2%, rgba(245, 247, 249, 0.98) 100%),
    #f4f7f9;
}

.login-page::before {
  content: "";
  position: absolute;
  inset: 0;
  pointer-events: none;
  background-image:
    linear-gradient(rgba(255, 255, 255, 0.055) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.05) 1px, transparent 1px);
  background-size: 46px 46px;
  mask-image: linear-gradient(90deg, #000 0%, rgba(0, 0, 0, 0.72) 42%, transparent 68%);
}

.brand-panel,
.login-card {
  position: relative;
  z-index: 1;
}

.brand-panel {
  display: flex;
  align-items: center;
  min-height: 360px;
}

.brand-panel h1 {
  margin: 0;
  color: #f8fbfb;
  font-family: "STSong", "SimSun", var(--font-display);
  font-size: clamp(58px, 9vw, 116px);
  font-weight: 900;
  line-height: 1;
  letter-spacing: 0;
  text-shadow: 0 24px 46px rgba(0, 0, 0, 0.26);
}

.brand-panel h1::after {
  content: "";
  display: block;
  width: min(220px, 54%);
  height: 5px;
  margin-top: 24px;
  border-radius: 999px;
  background: linear-gradient(90deg, #d9a04f 0%, rgba(217, 160, 79, 0.08) 100%);
}

.login-card {
  width: 100%;
  padding: clamp(26px, 4vw, 38px);
  border: 1px solid rgba(255, 255, 255, 0.78);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.9);
  box-shadow: 0 26px 70px rgba(18, 47, 56, 0.18);
  backdrop-filter: blur(16px);
}

.login-card__header {
  margin-bottom: 26px;
}

.login-card__header h2 {
  margin: 0;
  color: var(--color-primary-strong);
  font-family: var(--font-display);
  font-size: 30px;
  line-height: 1.2;
  letter-spacing: 0;
}

.login-form {
  display: grid;
  gap: 2px;
}

.login-form :deep(.el-form-item) {
  margin-bottom: 20px;
}

.login-form :deep(.el-form-item__label) {
  margin-bottom: 8px;
  color: var(--color-text);
  font-weight: 700;
  line-height: 1.2;
}

.login-form :deep(.el-input__wrapper) {
  min-height: 52px;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.96);
  box-shadow: 0 0 0 1px rgba(16, 47, 54, 0.1) inset;
  transition: box-shadow 0.2s ease, background 0.2s ease;
}

.login-form :deep(.el-input__wrapper:hover),
.login-form :deep(.el-input__wrapper.is-focus) {
  background: #fff;
  box-shadow:
    0 0 0 1px rgba(22, 107, 117, 0.24) inset,
    0 12px 24px rgba(22, 107, 117, 0.08);
}

.login-form :deep(.el-input__prefix) {
  color: var(--color-primary);
}

.form-actions {
  display: grid;
  grid-template-columns: 1.35fr 1fr;
  gap: 12px;
  margin-top: 4px;
}

.form-actions .el-button {
  min-height: 50px;
  border-radius: 8px;
  font-size: 15px;
}

.form-actions .el-button + .el-button {
  margin-left: 0;
}

@media (max-width: 900px) {
  .login-page {
    grid-template-columns: 1fr;
    align-content: center;
    background:
      linear-gradient(180deg, rgba(13, 37, 43, 0.96) 0%, rgba(18, 52, 59, 0.94) 43%, rgba(242, 246, 248, 0.98) 43.2%, rgba(245, 247, 249, 1) 100%),
      #f4f7f9;
  }

  .login-page::before {
    mask-image: linear-gradient(180deg, #000 0%, rgba(0, 0, 0, 0.72) 44%, transparent 76%);
  }

  .brand-panel {
    justify-content: center;
    min-height: 190px;
    text-align: center;
  }

  .brand-panel h1::after {
    margin-right: auto;
    margin-left: auto;
  }

  .login-card {
    max-width: 520px;
    margin: 0 auto;
  }
}

@media (max-width: 520px) {
  .login-page {
    gap: 18px;
    padding: 18px;
  }

  .brand-panel {
    min-height: 150px;
  }

  .brand-panel h1 {
    font-size: 48px;
  }

  .brand-panel h1::after {
    height: 4px;
    margin-top: 16px;
  }

  .login-card {
    padding: 22px;
  }

  .login-card__header h2 {
    font-size: 26px;
  }

  .form-actions {
    grid-template-columns: 1fr;
  }
}
</style>
