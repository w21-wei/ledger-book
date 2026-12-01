import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// /api 开头的请求转发给 Flask（5001 端口，避开成绩系统的 5000）
// 开发期前端跑在 5173，浏览器只和它说话，跨域被代理消化掉
export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:5001',
    },
  },
})
