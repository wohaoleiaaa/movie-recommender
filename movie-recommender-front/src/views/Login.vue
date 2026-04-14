<!-- Login.vue登录页 -->
<template>
  <!-- 登录页容器：全屏渐变背景，居中布局 -->
  <div class="login-container">
    <!-- 登录框：白色卡片，带阴影 -->
    <div class="login-box">
      <!-- 标题 -->
      <h2 class="login-title">电影推荐系统</h2>

      <!-- Element Plus 表单组件 -->
      <el-form
        ref="loginFormRef"
        :model="loginForm"
        :rules="loginRules"
        label-width="80px"
        class="login-form"
        status-icon
      >
        <!-- 账号输入框：clearable 开启清空按钮 -->
        <el-form-item label="账号" prop="username">
          <el-input
            v-model="loginForm.username"
            placeholder="请输入账号"
            clearable
          ></el-input>
        </el-form-item>

        <!-- 密码输入框：show-password 显示/隐藏切换，clearable 开启清空按钮 -->
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="loginForm.password"
            type="password"
            placeholder="请输入密码"
            show-password
            clearable
          ></el-input>
        </el-form-item>

        <!-- 按钮组：登录+注册并排显示 -->
        <el-form-item>
          <div class="button-group">
            <el-button type="primary" @click="handleLogin">登录</el-button>
            <el-button @click="handleRegister">注册</el-button>
          </div>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script>
export default {
  name: 'LoginView'
}
</script>

<script setup>
// 引入 Vue 核心功能
import { ref, reactive } from 'vue'
// 引入路由：用于页面跳转
import { useRouter } from 'vue-router'
// 引入 Element Plus 消息提示组件
import { ElMessage } from 'element-plus'
// 引入封装好的 axios 请求工具
import request from '../utils/request'

// 初始化路由实例
const router = useRouter()
// 表单引用：用于调用表单校验方法
const loginFormRef = ref(null)

// =========================
// 1. 表单数据定义
// =========================
const loginForm = reactive({
  username: '', // 用户名
  password: ''  // 密码
})

// =========================
// 2. 表单校验规则
// =========================
const loginRules = reactive({
  // 用户名校验：必填，失去焦点时触发
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  // 密码校验：必填，失去焦点时触发
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
})

// =========================
// 3. 登录方法
// =========================
const handleLogin = async () => {
  // 第一步：先做表单校验
  const valid = await loginFormRef.value.validate().catch(() => false)

  if (!valid) {
    ElMessage.warning('请完善登录信息')
    return
  }

  // 第二步：校验通过，发送登录请求
  try {
    const res = await request.post('/user/login', loginForm)

    if (res.code === 200) {
      ElMessage.success('登录成功！')
      localStorage.setItem('userInfo', JSON.stringify(res.data))
      router.push('/home')
    } else {
      ElMessage.error(res.msg)
    }
  } catch (error) {
    ElMessage.error('登录失败，请检查后端服务是否启动')
    console.error('登录报错详情：', error)
  }
}

// =========================
// 4. 注册方法
// =========================
const handleRegister = async () => {
  const valid = await loginFormRef.value.validate().catch(() => false)

  if (!valid) {
    ElMessage.warning('请完善注册信息')
    return
  }

  try {
    const res = await request.post('/user/register', loginForm)

    if (res.code === 200) {
      ElMessage.success('注册成功！请登录')
    } else {
      ElMessage.error(res.msg)
    }
  } catch (error) {
    ElMessage.error('注册失败，请检查后端服务是否启动')
    console.error('注册报错详情：', error)
  }
}
</script>

<style scoped>
/* 登录页容器样式：全屏渐变背景，垂直水平居中 */
.login-container {
  width: 100vw;
  height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  justify-content: center;
  align-items: center;
}

/* 登录框样式：白色卡片，圆角，阴影 */
.login-box {
  width: 400px;
  padding: 30px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 0 20px rgba(0,0,0,0.1);
}

/* 标题样式：居中，深色 */
.login-title {
  text-align: center;
  margin-bottom: 30px;
  color: #303133;
}

/* 按钮组样式：Flex布局，让两个按钮并排，平分宽度 */
.button-group {
  width: 100%;
  display: flex;
  gap: 15px;
}

/* 让按钮平分宽度 */
.button-group .el-button {
  flex: 1;
}
</style>
