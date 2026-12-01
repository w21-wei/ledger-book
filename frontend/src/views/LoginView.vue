<script setup>
// Composition API 第一课：<script setup> 是 Vue3 推荐写法
// 顶层 import / 变量 / 函数自动暴露给模板，不需要 data()/methods() 包一层
// ref() 创建响应式数据：.value 读写，模板里直接用
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const username = ref('')
const password = ref('')
const message = ref('')

async function submit() {
    // M1 骨架期先走通链路：按钮 → 提示。真实接口在下一步接入
    message.value = `登录请求将发送：${username.value || '(空)'}`
}
</script>

<template>
    <div class="login">
        <h1>💰 记账本</h1>
        <input v-model="username" placeholder="用户名">
        <input v-model="password" type="password" placeholder="密码">
        <button @click="submit">登录</button>
        <p class="msg">{{ message }}</p>
    </div>
</template>

<style scoped>
.login { max-width: 320px; margin: 80px auto; display: flex; flex-direction: column; gap: 12px; }
.login input { padding: 10px 12px; border: 1px solid #d0d7de; border-radius: 6px; }
.login button { padding: 10px; border: none; border-radius: 6px; background: #3498db; color: #fff; cursor: pointer; }
.msg { font-size: 13px; color: #e67e22; text-align: center; }
</style>
