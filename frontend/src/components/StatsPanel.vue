<script setup>
// 统计面板：月度总览 + 支出分类饼图 + 每日趋势折线图。
// ECharts 用法三步：init(容器) → setOption(配置) → 响应式更新时 setOption 覆盖。
// 新知识：onMounted + onBeforeUnmount 生命周期配对（组件卸载时释放图表实例）。
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import { api } from '../api'

// refreshKey：父组件每次"记/改/删账"后把它 +1，watch 到变化就重新拉统计。
// 这是父子组件通信的常用模式：数据变更事件向上、刷新指令向下（props 向下）
const props = defineProps({
    refreshKey: { type: Number, default: 0 },
})

const month = ref(new Date().toISOString().slice(0, 7))  // 当前月 YYYY-MM

const summary = ref({ income: 0, expense: 0, balance: 0 })
const pieEl = ref(null)     // 模板 ref="pieEl" 的 DOM 容器
const lineEl = ref(null)
let pieChart = null         // ECharts 实例（非响应式数据，不用 ref 包）
let lineChart = null

const monthLabel = computed(() => {
    const [y, m] = month.value.split('-')
    return `${y} 年 ${Number(m)} 月`
})

function shiftMonth(delta) {
    const [y, m] = month.value.split('-').map(Number)
    const d = new Date(y, m - 1 + delta, 1)
    month.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
    load()
}

function renderPie(breakdown) {
    pieChart.setOption({
        title: { text: '支出分类占比', left: 'center', textStyle: { fontSize: 14 } },
        tooltip: { trigger: 'item', formatter: '{b}: {c} 元 ({d}%)' },
        series: [{
            type: 'pie',
            radius: ['35%', '65%'],       // 环形图
            data: breakdown.map(b => ({ name: b.category, value: b.total })),
            label: { formatter: '{b}\n{d}%' },
        }],
    })
}

function renderLine(daily, monthStr) {
    // 把当月每一天都补齐（没账的日子补 0），折线才连续
    const [y, m] = monthStr.split('-').map(Number)
    const days = new Date(y, m, 0).getDate()          // 当月天数
    const map = Object.fromEntries(daily.map(d => [d.date, d.total]))
    const dates = [], values = []
    for (let i = 1; i <= days; i++) {
        const key = `${monthStr}-${String(i).padStart(2, '0')}`
        dates.push(String(i))
        values.push(map[key] || 0)
    }
    lineChart.setOption({
        title: { text: '每日支出趋势', left: 'center', textStyle: { fontSize: 14 } },
        tooltip: { trigger: 'axis', formatter: p => `${monthStr}-${p[0].name}：${p[0].value} 元` },
        xAxis: { type: 'category', data: dates },
        yAxis: { type: 'value' },
        series: [{ type: 'line', data: values, smooth: true, areaStyle: {} }],
    })
}

async function load() {
    const qs = `?month=${month.value}`
    const [s, pie, daily] = await Promise.all([          // 三个请求并行发出
        api(`/api/stats${qs}`),
        api(`/api/stats/categories${qs}`),
        api(`/api/stats/daily${qs}`),
    ])
    summary.value = s
    renderPie(pie)
    renderLine(daily, month.value)
}

onMounted(async () => {
    await nextTick()                     // 等 DOM 渲染完才能 init 图表容器
    pieChart = echarts.init(pieEl.value)
    lineChart = echarts.init(lineEl.value)
    await load()
})

// 记/改/删账后自动刷新图表
watch(() => props.refreshKey, (n, old) => {
    if (n !== old) load()
})

// 组件卸载时释放实例（否则内存泄漏）
onBeforeUnmount(() => {
    pieChart?.dispose()
    lineChart?.dispose()
})
</script>

<template>
    <div class="stats">
        <div class="month-bar">
            <button @click="shiftMonth(-1)">← 上月</button>
            <strong>{{ monthLabel }}</strong>
            <button @click="shiftMonth(1)">下月 →</button>
        </div>

        <div class="cards">
            <div class="card"><span>收入</span><em class="in">+{{ summary.income.toFixed(2) }}</em></div>
            <div class="card"><span>支出</span><em class="out">-{{ summary.expense.toFixed(2) }}</em></div>
            <div class="card"><span>结余</span><em :class="summary.balance >= 0 ? 'in' : 'out'">
                {{ summary.balance.toFixed(2) }}</em></div>
        </div>

        <div ref="pieEl" class="chart"></div>
        <div ref="lineEl" class="chart"></div>
    </div>
</template>

<style scoped>
.stats { margin-bottom: 24px; }
.month-bar { display: flex; justify-content: center; align-items: center; gap: 16px; margin-bottom: 12px; }
.month-bar button { padding: 4px 12px; border: 1px solid #d0d7de; border-radius: 6px; background: #fff; cursor: pointer; }
.cards { display: flex; gap: 10px; margin-bottom: 12px; }
.card { flex: 1; background: #fff; border-radius: 8px; padding: 12px; text-align: center; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
.card span { display: block; font-size: 13px; color: #888; }
.card em { font-style: normal; font-weight: bold; font-size: 18px; }
.in { color: #1e8449; }
.out { color: #c0392b; }
.chart { height: 280px; background: #fff; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 12px; }
</style>
