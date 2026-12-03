<script setup>
// 分类管理面板：列表 + 删除 + 新增。
// 数据自己拉（挂载时 + 父组件 refreshKey 变化时），变更后广播 changed 让父组件联动。
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'

const props = defineProps({
    refreshKey: { type: Number, default: 0 },  // 保留扩展口：父组件可强制刷新
})
const emit = defineEmits(['changed'])

const categories = ref([])
const newName = ref('')
const newKind = ref('expense')
const message = ref('')
const busy = ref(false)

const expenseCats = computed(() => categories.value.filter(c => c.kind === 'expense'))
const incomeCats = computed(() => categories.value.filter(c => c.kind === 'income'))

async function load() {
    categories.value = await api('/api/categories')
}
onMounted(load)

async function remove(cat) {
    if (!confirm(`删除分类"${cat.name}"？其下账目会保留并显示为"已删分类"`)) return
    message.value = ''
    try {
        const data = await api(`/api/categories/${cat.id}`, { method: 'DELETE' })
        message.value = data.message
        await load()
        emit('changed')
    } catch (e) {
        message.value = e.message
    }
}

async function add() {
    if (busy.value) return
    message.value = ''
    if (!newName.value.trim()) { message.value = '请输入分类名'; return }
    busy.value = true
    try {
        const data = await api('/api/categories', {
            method: 'POST',
            body: { name: newName.value.trim(), kind: newKind.value },
        })
        message.value = data.message
        newName.value = ''
        await load()
        emit('changed')
    } catch (e) {
        message.value = e.message
    } finally {
        busy.value = false
    }
}
</script>

<template>
    <div class="cat-panel">
        <h3>🗂️ 分类管理</h3>

        <div class="add-row">
            <select v-model="newKind">
                <option value="expense">支出</option>
                <option value="income">收入</option>
            </select>
            <input v-model="newName" maxlength="20" placeholder="新分类名"
                   @keyup.enter="add">
            <button :disabled="busy" @click="add">添加</button>
        </div>

        <div class="groups">
            <div class="group">
                <strong>支出分类</strong>
                <span v-for="c in expenseCats" :key="c.id" class="chip">
                    {{ c.name }}
                    <button class="del" @click="remove(c)">✕</button>
                </span>
            </div>
            <div class="group">
                <strong>收入分类</strong>
                <span v-for="c in incomeCats" :key="c.id" class="chip">
                    {{ c.name }}
                    <button class="del" @click="remove(c)">✕</button>
                </span>
            </div>
        </div>

        <p class="msg">{{ message }}</p>
    </div>
</template>

<style scoped>
.cat-panel { background: #fff; border-radius: 8px; padding: 16px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 16px; }
.cat-panel h3 { margin: 0 0 10px; font-size: 16px; }
.add-row { display: flex; gap: 8px; margin-bottom: 12px; }
.add-row select, .add-row input { padding: 8px 10px; border: 1px solid #d0d7de; border-radius: 6px; }
.add-row input { flex: 1; }
.add-row button { padding: 8px 16px; border: none; border-radius: 6px; background: #3498db; color: #fff; cursor: pointer; }
.groups { display: flex; flex-direction: column; gap: 8px; }
.group { font-size: 13px; }
.group strong { display: block; color: #888; margin-bottom: 4px; }
.chip { display: inline-block; margin: 0 6px 6px 0; padding: 4px 10px; background: #eaf4fd; border-radius: 12px; }
.del { background: none; border: none; color: #c0392b; cursor: pointer; padding: 0 0 0 4px; }
.msg { font-size: 13px; color: #e67e22; min-height: 1em; margin: 8px 0 0; }
</style>
