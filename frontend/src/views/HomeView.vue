<script setup>
// 首页 = 记账工作台：表单 + 列表 + 分页。
// Composition API 编排：onMounted 拉数据，ref 管状态，函数处理事件。
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import RecordForm from '../components/RecordForm.vue'
import RecordList from '../components/RecordList.vue'
import StatsPanel from '../components/StatsPanel.vue'
import PasswordForm from '../components/PasswordForm.vue'
import CategoryManager from '../components/CategoryManager.vue'

const router = useRouter()
const username = localStorage.getItem('username') || '(未知)'

const records = ref([])
const page = ref(1)
const perPage = 10
const total = ref(0)
const totalPages = ref(1)
const message = ref('')
const editing = ref(null)   // 正在编辑的账目（null = 表单处于新增模式）
const statsTick = ref(0)    // 记/改/删账后 +1，通知统计面板刷新
const showPwForm = ref(false)  // 修改密码面板开关
const showCatPanel = ref(false) // 分类管理面板开关
const catTick = ref(0)      // 分类增删后 +1，通知记账表单刷新分类下拉

function onCategoriesChanged() {
    catTick.value++
}

function onPwDone() {
    showPwForm.value = false
    message.value = '密码修改成功，下次登录请使用新密码'
}

async function loadRecords() {
    try {
        const data = await api(`/api/records?page=${page.value}&per_page=${perPage}`)
        records.value = data.records
        total.value = data.total
        totalPages.value = data.total_pages
        page.value = data.page           // 后端可能纠正页码
    } catch (e) {
        message.value = e.message
    }
}

onMounted(loadRecords)

function onSaved() {
    editing.value = null
    message.value = ''
    statsTick.value++               // 图表跟着最新数据走
    loadRecords()
}

async function onRemove(id) {
    if (!confirm('确定删除这一笔吗？')) return
    try {
        const data = await api(`/api/records/${id}`, { method: 'DELETE' })
        message.value = data.message
        statsTick.value++
        loadRecords()
    } catch (e) {
        message.value = e.message
    }
}

function startEdit(r) {
    // 列表接口已返回 category_id，直接回填表单
    editing.value = { ...r, categoryId: r.category_id }
}

function goPage(p) {
    page.value = p
    loadRecords()
}

function logout() {
    localStorage.clear()
    router.push('/login')
}
</script>

<template>
    <div class="home">
        <header>
            <h1>💰 记账本</h1>
            <span>
                {{ username }}
                <button class="link" @click="showCatPanel = !showCatPanel">分类</button>
                <button class="link" @click="showPwForm = !showPwForm">改密码</button>
                <button class="link" @click="logout">退出</button>
            </span>
        </header>

        <CategoryManager v-if="showCatPanel" :refresh-key="catTick" @changed="onCategoriesChanged" />
        <PasswordForm v-if="showPwForm" @done="onPwDone" @cancel="showPwForm = false" />

        <RecordForm :initial="editing" :refresh-key="catTick" @saved="onSaved" @cancel="editing = null" />

        <StatsPanel :refresh-key="statsTick" />

        <p v-if="message" class="msg">{{ message }}</p>
        <p v-if="total === 0" class="empty">还没有账目，在上面记第一笔吧</p>

        <RecordList
            v-else
            :records="records"
            @edit="startEdit"
            @remove="onRemove"
        />

        <div class="pager" v-if="totalPages > 1">
            <button :disabled="page <= 1" @click="goPage(page - 1)">← 上一页</button>
            <span>第 {{ page }} / {{ totalPages }} 页 · 共 {{ total }} 笔</span>
            <button :disabled="page >= totalPages" @click="goPage(page + 1)">下一页 →</button>
        </div>
    </div>
</template>

<style scoped>
.home { max-width: 640px; margin: 30px auto; padding: 0 16px; }
header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
header h1 { font-size: 22px; margin: 0; }
.link { background: none; border: none; color: #e74c3c; cursor: pointer; }
.msg { color: #e67e22; font-size: 13px; text-align: center; }
.empty { text-align: center; color: #999; padding: 30px 0; }
.pager { display: flex; gap: 12px; align-items: center; justify-content: center; margin: 16px 0; font-size: 14px; }
.pager button { padding: 6px 14px; border: 1px solid #d0d7de; border-radius: 6px; background: #fff; cursor: pointer; }
.pager button:disabled { opacity: 0.4; cursor: not-allowed; }
</style>
