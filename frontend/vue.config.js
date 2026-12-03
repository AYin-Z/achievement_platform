const { defineConfig } = require('@vue/cli-service')

module.exports = defineConfig({
  transpileDependencies: true,
  
  // 开发服务器配置
  devServer: {
    port: 8080,
    host: '127.0.0.1',      // 仅本机监听；公网访问只经 cloudflared 隧道进入
    open: false,
    allowedHosts: 'all',    // 允许经隧道域名（*.trycloudflare.com）访问，否则报 Invalid Host header
    historyApiFallback: { disableDotRule: true },  // vue-router history 模式下深链接/刷新不 404
    hot: false,             // 关掉 HMR，避免隧道下的 websocket 连接告警
    liveReload: false,
    // 代理配置：/api 与 /uploads 都转发到本地后端，浏览器侧只需同源访问
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
        secure: false
      },
      '/uploads': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
        secure: false
      }
    }
  },
  
  // 生产环境配置：使用绝对路径，避免嵌套路由下静态资源相对路径解析错误
  publicPath: process.env.NODE_ENV === 'production' ? '/' : '/',
  outputDir: 'dist',
  assetsDir: 'static',
  
  // CSS配置
  css: {
    loaderOptions: {
      sass: {
        additionalData: `@import "@/styles/variables.scss";`
      }
    }
  },
  
  // 链式操作配置
  chainWebpack: config => {
    // 设置别名
    config.resolve.alias
      .set('@', require('path').resolve(__dirname, 'src'))
      .set('components', require('path').resolve(__dirname, 'src/components'))
      .set('views', require('path').resolve(__dirname, 'src/views'))
      .set('utils', require('path').resolve(__dirname, 'src/utils'))
      .set('api', require('path').resolve(__dirname, 'src/api'))
  }
})