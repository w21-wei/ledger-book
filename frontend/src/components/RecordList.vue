<script setup>
// 账目列表：纯展示 + 广播（edit/remove 事件交回父组件处理）
// Composition API 模板里不用再写 this，直接用顶层变量
defineProps({
    records: { type: Array, required: true },
})
const emit = defineEmits(['edit', 'remove'])

function fmt(n) {
    return Number(n).toFixed(2)
}
</script>

<template>
    <table>
        <thead>
            <tr>
                <th>日期</th><th>分类</th><th>备注</th><th>金额</th><th>操作</th>
            </tr>
        </thead>
        <tbody>
            <tr v-for="r in records" :key="r.id">
                <td>{{ r.spent_on }}</td>
                <td>{{ r.category }}</td>
                <td>{{ r.note || '—' }}</td>
                <td :class="r.kind">
                    {{ r.kind === 'income' ? '+' : '-' }}{{ fmt(r.amount) }}
                </td>
                <td>
                    <button class="edit-btn" @click="emit('edit', r)">改</button>
                    <button class="del-btn" @click="emit('remove', r.id)">删</button>
                </td>
            </tr>
        </tbody>
    </table>
</template>

<style scoped>
table { border-collapse: collapse; width: 100%; background: #fff; box-shadow: 0 2px 8px rgba(0,0,0,0.08); border-radius: 8px; overflow: hidden; }
th { background: #3498db; color: #fff; padding: 10px 16px; font-size: 14px; }
td { padding: 10px 16px; text-align: center; border-top: 1px solid #ecf0f1; font-size: 14px; }
td.income { color: #1e8449; font-weight: bold; }
td.expense { color: #c0392b; font-weight: bold; }
button { background: none; border: none; cursor: pointer; font-size: 13px; margin: 0 4px; }
.edit-btn { color: #3498db; }
.del-btn { color: #c0392b; }
button:hover { text-decoration: underline; }
</style>
