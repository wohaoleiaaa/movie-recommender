import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'
import Login from '../views/Login.vue'
import Recommend from '../views/Recommend.vue'
import UserInfo from '../views/UserInfo.vue'
import MovieDetail from '../views/MovieDetail.vue'
import Admin from '../views/Admin.vue'
import request from '../utils/request'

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
  routes
})

// 路由守卫：通过服务端会话确认登录状态和管理员权限
router.beforeEach(async (to, from, next) => {
  if (!to.meta.requiresAuth) {
    if (to.path === '/login') {
      try {
        const res = await request.get('/user/me')
        if (res.code === 200) {
          localStorage.setItem('userInfo', JSON.stringify(res.data))
          return next('/home')
        }
      } catch (error) {
        localStorage.removeItem('userInfo')
      }
    }
    return next()
  }

  try {
    const res = await request.get('/user/me')
    if (res.code !== 200) {
      throw new Error('invalid auth state')
    }

    localStorage.setItem('userInfo', JSON.stringify(res.data))

    if (to.meta.requiresAdmin && res.data.role !== 1) {
      return next('/home')
    }

    return next()
  } catch (error) {
    localStorage.removeItem('userInfo')
    return next('/login')
  }
})

export default router
