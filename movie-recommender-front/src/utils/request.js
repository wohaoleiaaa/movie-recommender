// request.js - 用于创建axios实例并配置请求拦截器和响应拦截器
import axios from 'axios'

// 创建axios实例，配置后端接口基础地址
const request = axios.create({
  baseURL: 'http://127.0.0.1:5000/api', // 对应你的Flask后端地址
  timeout: 10000 // 请求超时时间
})

// 请求拦截器（统一处理请求）
request.interceptors.request.use(
  config => config,
  error => Promise.reject(error)
)

// 响应拦截器（统一处理接口返回）
request.interceptors.response.use(
  response => response.data, // 直接返回接口的核心数据
  error => Promise.reject(error)
)

export default request