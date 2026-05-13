// 文件说明：前端路由配置：定义页面路由与登录/权限守卫。

import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'
import AllMovies from '../views/AllMovies.vue'
import Ranking from '../views/Ranking.vue'
import Login from '../views/Login.vue'
import Recommend from '../views/Recommend.vue'
import UserInfo from '../views/UserInfo.vue'
import MovieDetail from '../views/MovieDetail.vue'
import Admin from '../views/Admin.vue'

const routes = [
  {
    path: '/',
    redirect: '/login'
  },
  {
    path: '/home',
    name: 'Home',
    component: Home,
    meta: { requiresAuth: true }
  },
  {
    path: '/all',
    name: 'AllMovies',
    component: AllMovies,
    meta: { requiresAuth: true }
  },
  {
    path: '/ranking',
    name: 'Ranking',
    component: Ranking,
    meta: { requiresAuth: true }
  },
  {
    path: '/login',
    name: 'Login',
    component: Login
  },
  {
    path: '/recommend',
    name: 'Recommend',
    component: Recommend,
    meta: { requiresAuth: true }
  },
  {
    path: '/user-info',
    name: 'UserInfo',
    component: UserInfo,
    meta: { requiresAuth: true }
  },
  {
    path: '/movie/:id',
    name: 'MovieDetail',
    component: MovieDetail,
    meta: { requiresAuth: true }
  },
  {
    path: '/admin',
    name: 'Admin',
    component: Admin,
    meta: { requiresAuth: true, requiresAdmin: true }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) {
      return savedPosition
    }
    if (to.hash) {
      return { el: to.hash, top: 0, behavior: 'smooth' }
    }
    return { left: 0, top: 0, behavior: 'auto' }
  }
})

// 函数说明：处理「readLocalUser」相关逻辑。
const readLocalUser = () => {
  const local = localStorage.getItem('userInfo')
  if (!local) return null
  try {
    return JSON.parse(local)
  } catch (error) {
    localStorage.removeItem('userInfo')
    return null
  }
}

// 路由守卫：仅做本地快速校验，避免守卫内网络请求造成页面空白等待
router.beforeEach(to => {
  const localUser = readLocalUser()

  if (!to.meta.requiresAuth) {
    return true
  }

  if (!localUser) return '/login'
  if (to.meta.requiresAdmin && localUser.role !== 1) return '/home'
  return true
})

export default router
