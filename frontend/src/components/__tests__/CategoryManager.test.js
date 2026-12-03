// CategoryManager 组件测试：列表分组、删除（含 confirm）、新增、changed 广播
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import CategoryManager from '../CategoryManager.vue'

const { apiMock } = vi.hoisted(() => ({ apiMock: vi.fn() }))
vi.mock('../../api', () => ({ api: apiMock }))

const fakeCategories = [
    { id: 1, name: '餐饮', kind: 'expense' },
    { id: 2, name: '交通', kind: 'expense' },
    { id: 3, name: '工资', kind: 'income' },
]

beforeEach(() => {
    apiMock.mockReset()
    apiMock.mockImplementation(async (path) => {
        if (path === '/api/categories') return fakeCategories
        return { message: 'ok' }
    })
    vi.stubGlobal('confirm', vi.fn(() => true))   // 默认确认删除
})

describe('CategoryManager 组件', () => {
    it('按支出/收入分组渲染分类芯片', async () => {
        const wrapper = mount(CategoryManager)
        await flushPromises()

        const groups = wrapper.findAll('.group')
        expect(groups[0].text()).toContain('餐饮')
        expect(groups[0].text()).toContain('交通')
        expect(groups[1].text()).toContain('工资')
    })

    it('删除：confirm 确认后调 DELETE，重拉列表并广播 changed', async () => {
        const wrapper = mount(CategoryManager)
        await flushPromises()
        apiMock.mockClear()
        apiMock.mockImplementation(async (path) => {
            if (path === '/api/categories') {
                return fakeCategories.filter(c => c.id !== 1)   // 删掉后的列表
            }
            return { message: '分类已删除' }
        })

        await wrapper.findAll('.del')[0].trigger('click')       // 餐饮的 ✕
        await flushPromises()

        expect(confirm).toHaveBeenCalledOnce()
        expect(apiMock).toHaveBeenCalledWith('/api/categories/1', { method: 'DELETE' })
        expect(wrapper.emitted('changed')).toBeTruthy()
    })

    it('confirm 取消：不发删除请求', async () => {
        vi.stubGlobal('confirm', vi.fn(() => false))
        const wrapper = mount(CategoryManager)
        await flushPromises()
        apiMock.mockClear()

        await wrapper.findAll('.del')[0].trigger('click')
        expect(apiMock).not.toHaveBeenCalled()
        vi.unstubAllGlobals()
    })

    it('新增：POST 正确载荷，清空输入，广播 changed', async () => {
        const wrapper = mount(CategoryManager)
        await flushPromises()
        apiMock.mockClear()
        apiMock.mockImplementation(async (path) => {
            if (path === '/api/categories') return [...fakeCategories, { id: 9, name: '宠物', kind: 'expense' }]
            return { message: '分类已创建', id: 9 }
        })

        await wrapper.find('select').setValue('expense')
        await wrapper.find('input').setValue('宠物')
        await wrapper.find('.add-row button').trigger('click')
        await flushPromises()

        expect(apiMock).toHaveBeenCalledWith('/api/categories', {
            method: 'POST',
            body: { name: '宠物', kind: 'expense' },
        })
        expect(wrapper.find('input').element.value).toBe('')
        expect(wrapper.emitted('changed')).toBeTruthy()
    })

    it('新增空名：前端拦截不发请求', async () => {
        const wrapper = mount(CategoryManager)
        await flushPromises()
        apiMock.mockClear()

        await wrapper.find('.add-row button').trigger('click')
        expect(wrapper.text()).toContain('请输入分类名')
        expect(apiMock).not.toHaveBeenCalled()
    })
})
