// 文件说明：前端认证工具：负责读取并校验当前登录用户信息。

import request from './request'

export const loadUserInfo = async () => {
  const localUser = localStorage.getItem('userInfo')
  if (localUser) {
    try {
      return JSON.parse(localUser)
    } catch (error) {
      localStorage.removeItem('userInfo')
    }
  }

  try {
    const res = await request.get('/user/me')
    if (res?.code === 200 && res.data) {
      localStorage.setItem('userInfo', JSON.stringify(res.data))
      return res.data
    }
  } catch (error) {
    // Ignore and fallback to null below.
  }

  return null
}
