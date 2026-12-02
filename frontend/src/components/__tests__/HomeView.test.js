// HomeView 工作台页面测试。
// 特点：挂载即拉数据 + 组合两个子组件（RecordForm/RecordList），mock api 时要兼顾
// 子组件的 /api/categories 请求 —— 分诊台模式复用。
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import HomeView from '../../views/HomeView.vue'

const { apiMock, pushMock } = vi.hoisted(() => ({ apiMock: vi.fn(), pushMock: vi.fn() }))
vi.mock('../../api', () => ({ api: apiMock }))
vi.mock('vue-router', () => ({ useRouter: () => ({ push: pushMock }) }))
// HomeView 会渲染 StatsPanel 子组件：echarts 也必须替身（happy-dom 无画布）
vi.mock('echarts', () => ({
    init: vi.fn(() => ({ setOption: vi.fn(), dispose: vi.fn() })),
}))

const row = (id, amount = 10) => ({
    id, amount, kind: 'expense', note: 'x', spent_on: '2026-12-01',
    category_id: 1, category: '餐饮',
})

beforeEach(() => {
    localStorage.clear()
    localStorage.setItem('token', 't')
    localStorage.setItem('username', 'alice')
    apiMock.mockReset()
    apiMock.mockImplementation(async (path) => {
        if (path === '/api/categories') {
            return [{ id: 1, name: '餐饮', kind: 'expense' }]
        }
        // StatsPanel 子组件的三类统计请求（分诊台别忘了子组件）
        if (path.includes('/api/stats/categories')) return []
        if (path.includes('/api/stats/daily')) return []
        if (path.includes('/api/stats')) return { income: 0, expense: 0, balance: 0 }
        // /api/records?page=N&per_page=10
        const page = Number(path.split('page=')[1].split('&')[0])
        return {
            records: page === 1 ? [row(1, 10), row(2, 20)] : [row(3, 30)],
            total: 12, page, per_page: 10, total_pages: 2,
        }
    })
})

function mountView() {
    return mount(HomeView)
}

describe('HomeView 工作台页面', () => {
    it('显示登录人姓名；有数据时渲染列表和分页文字', async () => {
        const wrapper = mountView()
        await flushPromises()

        expect(wrapper.text()).toContain('alice')                    // 顶栏显示登录人
        expect(wrapper.text()).toContain('退出')
        expect(wrapper.findAll('tbody tr').length).toBe(2)
        expect(wrapper.text()).toContain('第 1 / 2 页 · 共 12 笔')
    })

    it('空账目：显示引导文案，不渲染表格和分页', async () => {
        // 覆盖式 mock 也要保留其他路由的分支（StatsPanel 还要拉统计）
        apiMock.mockImplementation(async (path) => {
            if (path === '/api/categories') return []
            if (path.includes('/api/stats/categories')) return []
            if (path.includes('/api/stats/daily')) return []
            if (path.includes('/api/stats')) return { income: 0, expense: 0, balance: 0 }
            return { records: [], total: 0, page: 1, per_page: 10, total_pages: 1 }
        })
        const wrapper = mountView()
        await flushPromises()

        expect(wrapper.text()).toContain('还没有账目')
        expect(wrapper.find('table').exists()).toBe(false)
        expect(wrapper.find('.pager').exists()).toBe(false)
    })

    it('点下一页：用 page=2 重新拉取并更新列表', async () => {
        const wrapper = mountView()
        await flushPromises()
        apiMock.mockClear()

        await wrapper.findAll('.pager button')[1].trigger('click')
        await flushPromises()

        const call = apiMock.mock.calls.map(c => c[0]).find(p => p.includes('/api/records'))
        expect(call).toContain('page=2')
        expect(wrapper.findAll('tbody tr').length).toBe(1)     // 第 2 页只有一条
    })

    it('退出登录：清空 localStorage 并跳转登录页', async () => {
        const wrapper = mountView()
        await flushPromises()

        // 顶栏现在有两个 .link 按钮（改密码/退出），按文字精确定位
        const logoutBtn = wrapper.findAll('header .link').find(b => b.text() === '退出')
        await logoutBtn.trigger('click')
        expect(localStorage.getItem('token')).toBeNull()
        expect(pushMock).toHaveBeenCalledWith('/login')
    })
})
