<script setup>
// 记账表单：新增/编辑双模式。
// Composition API 要点：
//   - props 用 defineProps 声明，事件用 defineEmits（<script setup> 专用编译宏）
//   - watch 侦听 props.initial 变化 → 表单填充（进入编辑模式）
//   - computed 派生值：按当前类型过滤可选分类
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'

const props = defineProps({
    initial: { type: Object, default: null },  // 非 null = 编辑模式
    refreshKey: { type: Number, default: 0 },  // 分类管理变动后 +1，重新拉分类
})
const emit = defineEmits(['saved', 'cancel'])

const kinds = [
    { value: 'expense', label: '支出' },
    { value: 'income', label: '收入' },
]
const kind = ref('expense')
const amount = ref('')
const categoryId = ref('')
const note = ref('')
const spentOn = ref(new Date().toISOString().slice(0, 10))  // 今天 YYYY-MM-DD
const message = ref('')
const busy = ref(false)

const categories = ref([])
async function loadCategories() {
    categories.value = await api('/api/categories')
}
onMounted(loadCategories)

// 分类管理面板增删后，父组件让 refreshKey +1 → 这里重拉下拉框数据
watch(() => props.refreshKey, (n, old) => {
    if (n !== old) loadCategories()
})

const usableCategories = computed(() =>
    categories.value.filter(c => c.kind === kind.value)
)

// 切类型后，当前选中的分类可能不属于新类型 → 清空选择
watch(kind, () => { categoryId.value = '' })

// 编辑模式：把行数据填进表单
// immediate: 挂载时就带 initial 的情况（如路由直达编辑页）也要回填
watch(() => props.initial, (r) => {
    if (!r) return
    kind.value = r.kind
    amount.value = String(r.amount)
    categoryId.value = r.categoryId
    note.value = r.note || ''
    spentOn.value = r.spentOn
}, { immediate: true })

async function submit() {
    if (busy.value) return
    message.value = ''
    const payload = {
        amount: parseFloat(amount.value),
        kind: kind.value,
        category_id: Number(categoryId.value),
        note: note.value,
        spent_on: spentOn.value,
    }
    busy.value = true
    try {
        if (props.initial) {
            await api(`/api/records/${props.initial.id}`, { method: 'PUT', body: payload })
            message.value = '修改成功'
        } else {
            await api('/api/records', { method: 'POST', body: payload })
            message.value = '记账成功'
            amount.value = ''
            note.value = ''
        }
        emit('saved')
    } catch (e) {
        message.value = e.message
    } finally {
        busy.value = false
    }
}
</script>

<template>
    <div class="form">
        <div class="kinds">
            <button v-for="k in kinds" :key="k.value"
                    :class="{ active: kind === k.value }"
                    @click="kind = k.value">{{ k.label }}</button>
        </div>
        <input v-model="amount" inputmode="decimal" placeholder="金额">
        <select v-model="categoryId">
            <option value="" disabled>选择分类</option>
            <option v-for="c in usableCategories" :key="c.id" :value="c.id">{{ c.name }}</option>
        </select>
        <input v-model="spentOn" type="date">
        <input v-model="note" maxlength="100" placeholder="备注（选填）">
        <button :disabled="busy" @click="submit">
            {{ initial ? '保存修改' : '记一笔' }}
        </button>
        <button v-if="initial" class="ghost" @click="emit('cancel')">取消编辑</button>
        <p class="msg">{{ message }}</p>
    </div>
</template>

<style scoped>
.form { display: flex; flex-direction: column; gap: 10px; margin-bottom: 20px; }
.kinds { display: flex; gap: 8px; }
.kinds button { flex: 1; padding: 8px; border: 1px solid #d0d7de; background: #fff; border-radius: 6px; cursor: pointer; }
.kinds button.active { background: #3498db; color: #fff; border-color: #3498db; }
.form input, .form select { padding: 10px 12px; border: 1px solid #d0d7de; border-radius: 6px; }
.form button { padding: 10px; border: none; border-radius: 6px; background: #3498db; color: #fff; cursor: pointer; }
.form .ghost { background: none; color: #666; border: 1px solid #d0d7de; }
.msg { font-size: 13px; color: #e67e22; min-height: 1em; margin: 0; text-align: center; }
</style>
