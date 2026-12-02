// StatsPanel 统计面板测试。
// 新招：mock 第三方库 —— happy-dom 没有画布，ECharts 画不了图，
// 但测试关心的是"我们算出来的配置对不对"，所以把 echarts 整个换成间谍：
// init 返回一个带 setOption/dispose 假实例，捕获每次 setOption 的入参做断言。
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import StatsPanel from '../StatsPanel.vue'

const { apiMock, setOptionMock } = vi.hoisted(() => ({
    apiMock: vi.fn(),
    setOptionMock: vi.fn(),
}))
vi.mock('../../api', () => ({ api: apiMock }))
vi.mock('echarts', () => ({
    init: vi.fn(() => ({ setOption: setOptionMock, dispose: vi.fn() })),
}))

beforeEach(() => {
    apiMock.mockReset()
    setOptionMock.mockClear()
    apiMock.mockImplementation(async (path) => {
        if (path.includes('/api/stats/categories')) {
            return [{ category: '餐饮', total: 66 }]
        }
        if (path.includes('/api/stats/daily')) {
            // 从请求里取月份，返回该月 5 号的一笔账（其余日子靠前端补零）
            const month = path.split('month=')[1]
            return [{ date: `${month}-05`, total: 10 }]
        }
        return { income: 5000, expense: 66, balance: 4934 }   // /api/stats
    })
})

function mountPanel() {
    return mount(StatsPanel)
}

describe('StatsPanel 组件', () => {
    it('挂载时并行加载三接口，总览卡片数字正确', async () => {
        const wrapper = mountPanel()
        await flushPromises()

        const month = new Date().toISOString().slice(0, 7)
        expect(apiMock).toHaveBeenCalledWith(`/api/stats?month=${month}`)
        expect(wrapper.text()).toContain('+5000.00')
        expect(wrapper.text()).toContain('-66.00')
        expect(wrapper.text()).toContain('4934.00')
    })

    it('两张图各被 setOption 一次（echarts 被替身顶替，不真画图）', async () => {
        mountPanel()
        await flushPromises()
        expect(setOptionMock).toHaveBeenCalledTimes(2)
        // 饼图数据：一个扇区
        const pieCall = setOptionMock.mock.calls[0][0]
        expect(pieCall.series[0].data).toEqual([{ name: '餐饮', value: 66 }])
    })

    it('折线图按当月天数补零：序列长度 = 当月天数，有账的日子才有值', async () => {
        mountPanel()
        await flushPromises()

        const lineCall = setOptionMock.mock.calls[1][0]
        const now = new Date()
        const daysInMonth = new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate()
        expect(lineCall.series[0].data.length).toBe(daysInMonth)
        expect(lineCall.series[0].data[4]).toBe(10)   // 5 号 = 10 元
        expect(lineCall.series[0].data[0]).toBe(0)    // 1 号补零
    })

    it('点下月：月份 +1，用新月份重新加载', async () => {
        const wrapper = mountPanel()
        await flushPromises()
        apiMock.mockClear()

        await wrapper.findAll('.month-bar button')[1].trigger('click')   // 下月 →
        await flushPromises()

        const now = new Date()
        const next = new Date(now.getFullYear(), now.getMonth() + 1, 1)
        const expected = `${next.getFullYear()}-${String(next.getMonth() + 1).padStart(2, '0')}`
        expect(apiMock).toHaveBeenCalledWith(`/api/stats?month=${expected}`)
        expect(wrapper.text()).toContain(next.getFullYear() + ' 年')
    })
})
