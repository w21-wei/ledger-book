<script setup>
// 登录/注册页：调真实 JWT 接口。
// 成功 → 令牌存 localStorage → 跳首页（守卫从此放行）
// 失败 → 显示后端的 error 信息
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const mode = ref('login')        // 'login' | 'register'，两个模式共用一套输入框
const username = ref('')
const password = ref('')
const message = ref('')
const busy = ref(false)          // 防连点：请求进行中禁用按钮

async function submit() {
    if (busy.value) return
    busy.value = true
    message.value = ''
    try {
        const res = await fetch(`/api/auth/${mode.value}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: username.value.trim(), password: password.value }),
        })
        const data = await res.json()
        if (res.ok) {
            localStorage.setItem('token', data.token)      // 守卫检查的就是这个键
            localStorage.setItem('username', data.username)
            router.push('/')                               // 令牌就位 → 进受保护页
        } else {
            message.value = data.error || '操作失败'
        }
    } catch {
        message.value = '网络错误：后端没启动？'
    } finally {
        busy.value = false
    }
}

function switchMode() {
    mode.value = mode.value === 'login' ? 'register' : 'login'
    message.value = ''
}
</script>

<template>
    <div class="login">
        <h1>💰 记账本</h1>
        <input v-model="username" placeholder="用户名" @keyup.enter="submit">
        <input v-model="password" type="password" placeholder="密码" @keyup.enter="submit">
        <button :disabled="busy" @click="submit">
            {{ busy ? '请稍候...' : (mode === 'login' ? '登录' : '注册') }}
        </button>
        <button class="switch" :disabled="busy" @click="switchMode">
            {{ mode === 'login' ? '没有账号？去注册' : '已有账号？去登录' }}
        </button>
        <p class="msg">{{ message }}</p>
    </div>
</template>

<style scoped>
.login { max-width: 320px; margin: 80px auto; display: flex; flex-direction: column; gap: 12px; }
.login h1 { text-align: center; }
.login input { padding: 10px 12px; border: 1px solid #d0d7de; border-radius: 6px; }
.login button { padding: 10px; border: none; border-radius: 6px; background: #3498db; color: #fff; cursor: pointer; }
.login button:disabled { opacity: 0.5; cursor: not-allowed; }
.login .switch { background: none; color: #3498db; font-size: 13px; }
.msg { font-size: 13px; color: #e67e22; text-align: center; min-height: 1em; }
</style>
