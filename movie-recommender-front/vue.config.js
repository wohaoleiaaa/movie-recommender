// 文件说明：前端构建配置：定义开发代理和 Vue CLI 构建行为。

const { defineConfig } = require('@vue/cli-service')

module.exports = defineConfig({
  transpileDependencies: true,
  lintOnSave: false, // 直接关掉ESLint检查，开发时更省心
  devServer: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true
      }
    }
  }
})
