import axios from 'axios'

// 后端服务地址（公共接口）
// 与 utils/request.js 保持一致：默认走相对路径，由当前站点反向代理 / dev-server 转发，
// 避免硬编码后端 IP、明文 HTTP（HTTPS 页面下会被浏览器按混合内容拦截）与跨域问题。
const API_BASE = process.env.VUE_APP_API_BASE || '/api'

// 创建公共API的axios实例，不需要认证
const publicRequest = axios.create({
  baseURL: API_BASE,
  timeout: 10000
})

// 公共API响应拦截器（简化版，不处理认证相关错误）
publicRequest.interceptors.response.use(
  response => {
    return response
  },
  error => {
    console.error('公共API请求失败:', error)
    return Promise.reject(error)
  }
)

// 获取公共成果列表
export function getPublicAchievements(params) {
  return publicRequest({
    url: '/public/achievements',
    method: 'get',
    params
  })
}

// 获取公共统计数据
export function getPublicStatistics() {
  return publicRequest({
    url: '/public/statistics',
    method: 'get'
  })
}

// 获取公共班级列表
export function getPublicClasses() {
  return publicRequest({
    url: '/public/classes',
    method: 'get'
  })
}

// 获取公共系统配置
export function getPublicConfig() {
  return publicRequest({
    url: '/public/config',
    method: 'get'
  })
}