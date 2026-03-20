<!-- Recommend.vue 个性化推荐页面 -->
<template>
  <div class="recommend-container">
    <el-container>
      <el-header class="header">
        <h2>为你专属推荐</h2>
        <el-button @click="goBack" style="margin-left: 20px">返回首页</el-button>
      </el-header>
      <el-main class="main">
        <el-row :gutter="20">
          <el-col :span="6" v-for="movie in recommendList" :key="movie.movie_id">
            <el-card class="movie-card" shadow="hover">
              <template #header>
                <span class="movie-title">{{ movie.title }}</span>
              </template>
              <p><strong>类型：</strong>{{ movie.genres }}</p>
            </el-card>
          </el-col>
        </el-row>
      </el-main>
    </el-container>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import request from '../utils/request'

const router = useRouter()
const recommendList = ref([])
const userInfo = ref({})

const goBack = () => router.push('/home')

// 获取个性化推荐结果
const getRecommend = async () => {
  try {
    const res = await request.get('/recommend/hybrid', {
      params: { user_id: userInfo.value.user_id, top_n: 12 }
    })
    if (res.code === 200) {
      recommendList.value = res.data
    }
  } catch (error) {
    ElMessage.error('获取推荐结果失败')
    console.error(error)
  }
}

onMounted(() => {
  const user = localStorage.getItem('userInfo')
  if (!user) {
    ElMessage.error('请先登录')
    router.push('/login')
    return
  }
  userInfo.value = JSON.parse(user)
  getRecommend()
})
</script>

<style scoped>
.header {
  background: #409eff;
  color: #fff;
  display: flex;
  align-items: center;
  padding: 0 20px;
}
.main {
  padding: 20px;
  background: #f5f7fa;
  min-height: calc(100vh - 60px);
}
.movie-card {
  margin-bottom: 20px;
  height: 180px;
}
.movie-title {
  display: block;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>