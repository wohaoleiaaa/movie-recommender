// request.js - 用于创建axios实例并配置请求拦截器和响应拦截器
import axios from 'axios'

const clearUserState = () => {
  localStorage.removeItem('userInfo')
}

// 创建axios实例，统一走同源 /api，再由 devServer 代理到 Flask
const request = axios.create({
  baseURL: '/api',
  withCredentials: true,
  timeout: 10000
})

// 请求拦截器（统一处理请求）
request.interceptors.request.use(
  config => config,
  error => Promise.reject(error)
)

// 响应拦截器（统一处理接口返回）
request.interceptors.response.use(
  response => response.data,
  error => {
    if (error.response?.status === 401) {
      clearUserState()
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

export default request
