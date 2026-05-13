// 文件说明：前端请求封装：统一 axios 配置与响应拦截处理。

// request.js - 用于创建axios实例并配置请求拦截器和响应拦截器
import axios from 'axios'

// 删除本地缓存的userInfo
const clearUserState = () => {
  localStorage.removeItem('userInfo')
}

// 创建axios实例，统一走同源 /api，再由 devServer 代理到 Flask。请求器
const request = axios.create({
  baseURL: '/api',//默认前缀，后面的get，post
  withCredentials: true,//请求时带cookie
  timeout: 10000
})

// 请求拦截器（统一处理请求）
request.interceptors.request.use(
  config => config,
  error => Promise.reject(error)//把错误抛给外层处理，axios基于promise
)

// 响应拦截器（统一处理接口返回）
request.interceptors.response.use(
  response => response.data,
  error => {
    if (error.response?.status === 401) {
      clearUserState()
    }
    return Promise.reject(error)
  }
)

export default request
