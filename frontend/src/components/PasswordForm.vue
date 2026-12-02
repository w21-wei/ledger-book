<script setup>
// 修改密码表单：旧密码 + 新密码 + 确认新密码。
// 三层校验：前端一致性与长度 → api 层令牌 → 后端 bcrypt 验证旧密码。
import { ref } from 'vue'
import { api } from '../api'

const emit = defineEmits(['done', 'cancel'])

const oldPw = ref('')
const newPw = ref('')
const confirmPw = ref('')
const message = ref('')
const busy = ref(false)

async function submit() {
    if (busy.value) return
    message.value = ''
    // 前端先拦一遍明显错误（省一次往返），后端仍是最终裁判
    if (newPw.value.length < 6) { message.value = '新密码至少 6 位'; return }
    if (newPw.value !== confirmPw.value) { message.value = '两次输入的新密码不一致'; return }
    if (newPw.value === oldPw.value) { message.value = '新密码不能与旧密码相同'; return }

    busy.value = true
    try {
        const data = await api('/api/auth/password', {
            method: 'PUT',
            body: { old_password: oldPw.value, new_password: newPw.value },
        })
        message.value = data.message
        oldPw.value = newPw.value = confirmPw.value = ''
        emit('done')
    } catch (e) {
        message.value = e.message
    } finally {
        busy.value = false
    }
}
</script>

<template>
    <div class="pw-form">
        <h3>🔑 修改密码</h3>
        <input v-model="oldPw" type="password" placeholder="旧密码">
        <input v-model="newPw" type="password" placeholder="新密码（至少 6 位）">
        <input v-model="confirmPw" type="password" placeholder="再输一遍新密码">
        <button :disabled="busy" @click="submit">{{ busy ? '提交中...' : '确认修改' }}</button>
        <button class="ghost" @click="emit('cancel')">取消</button>
        <p class="msg">{{ message }}</p>
    </div>
</template>

<style scoped>
.pw-form { display: flex; flex-direction: column; gap: 10px; background: #fff; border-radius: 8px; padding: 16px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 16px; }
.pw-form h3 { margin: 0; font-size: 16px; }
.pw-form input { padding: 10px 12px; border: 1px solid #d0d7de; border-radius: 6px; }
.pw-form button { padding: 10px; border: none; border-radius: 6px; background: #3498db; color: #fff; cursor: pointer; }
.pw-form button:disabled { opacity: 0.5; cursor: not-allowed; }
.pw-form .ghost { background: none; color: #666; border: 1px solid #d0d7de; }
.msg { font-size: 13px; color: #e67e22; min-height: 1em; margin: 0; text-align: center; }
</style>
