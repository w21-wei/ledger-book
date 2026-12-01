<script setup>
// 受保护首页：M2 将在这里展示账目列表。
// 现在验证三件事：守卫放行、读出登录人、退出登录闭环。
import { useRouter } from 'vue-router'

const router = useRouter()
const username = localStorage.getItem('username') || '(未知)'

function logout() {
    localStorage.removeItem('token')      // 无状态 JWT：退出=前端丢弃令牌
    localStorage.removeItem('username')
    router.push('/login')                 // 守卫随后也会拦截，双保险
}
</script>

<template>
    <div class="home">
        <h1>💰 记账本</h1>
        <p>你好，{{ username }}！JWT 已就位，这里是受保护的首页</p>
        <button @click="logout">退出登录</button>
    </div>
</template>

<style scoped>
.home { max-width: 600px; margin: 40px auto; text-align: center; }
.home button { padding: 8px 20px; border: none; border-radius: 6px; background: #e74c3c; color: #fff; cursor: pointer; }
</style>
