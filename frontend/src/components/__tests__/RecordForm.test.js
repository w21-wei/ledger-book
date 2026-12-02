// RecordForm 组件测试（从成绩系统移植的方法 + 一个新招）
// 新招：vi.mock 整模块替换 —— 不 mock 全局 fetch，而是把 '../api' 模块整个换成假货，
// 组件里 import 的 api 自动是假的。更干净，也不用关心 fetch 细节。
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import RecordForm from '../RecordForm.vue'

// 模块级 mock：hoisting 会把 vi.mock 提到最前，所以 mockApi 要用 vi.hoisted 创建
// 注意路径：vi.mock 相对"本测试文件"解析，__tests__ 在 components 下，要跳两级到 src/api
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
})

function mountForm(initial = null) {
    return mount(RecordForm, { props: { initial } })
}

describe('RecordForm 组件', () => {
    it('挂载时拉取分类，默认支出类型只显示支出分类', async () => {
        const wrapper = mountForm()
        await flushPromises()
        expect(apiMock).toHaveBeenCalledWith('/api/categories')

        const options = wrapper.findAll('select option')
        // 1 个占位 + 2 个支出分类，"工资"被过滤掉
        expect(options.length).toBe(3)
        expect(options.map(o => o.text())).toEqual(['选择分类', '餐饮', '交通'])
    })

    it('切到收入类型：分类下拉换成收入类，已选分类被清空', async () => {
        const wrapper = mountForm()
        await flushPromises()
        await wrapper.findAll('.kinds button')[1].trigger('click')  // 切"收入"

        const options = wrapper.findAll('select option')
        expect(options.map(o => o.text())).toEqual(['选择分类', '工资'])
    })

    it('合法新增：POST 正确载荷，清空金额备注，广播 saved', async () => {
        const wrapper = mountForm()
        await flushPromises()

        // 陷阱：select 的 DOM value 永远是字符串，setValue 必须传 '1' 而非 1
        await wrapper.find('input[placeholder="金额"]').setValue('23.5')
        await wrapper.find('select').setValue('1')             // 餐饮
        await wrapper.find('input[placeholder="备注（选填）"]').setValue('午餐')
        await wrapper.find('.form > button').trigger('click')
        await flushPromises()

        expect(apiMock).toHaveBeenCalledWith('/api/records', {
            method: 'POST',
            body: {
                amount: 23.5, kind: 'expense', category_id: 1,
                note: '午餐', spent_on: expect.any(String),  // 今天的日期，不精确断言
            },
        })
        expect(wrapper.find('input[placeholder="金额"]').element.value).toBe('')  // 已清空
        expect(wrapper.emitted('saved')).toBeTruthy()
        expect(wrapper.text()).toContain('记账成功')
    })

    it('编辑模式：initial 回填表单，提交走 PUT /api/records/<id>', async () => {
        const wrapper = mountForm({
            id: 7, kind: 'expense', amount: 30, categoryId: 2,
            note: '打车', spentOn: '2026-12-01',
        })
        await flushPromises()

        expect(wrapper.find('input[placeholder="金额"]').element.value).toBe('30')   // 已回填
        expect(wrapper.text()).toContain('保存修改')

        await wrapper.find('input[placeholder="金额"]').setValue('45')
        await wrapper.find('.form > button').trigger('click')
        await flushPromises()

        expect(apiMock).toHaveBeenCalledWith('/api/records/7', {
            method: 'PUT',
            body: expect.objectContaining({ amount: 45 }),
        })
        expect(wrapper.emitted('saved')).toBeTruthy()
    })

    it('后端报错：显示错误信息，不广播 saved', async () => {
        apiMock.mockImplementation(async (path) => {
            if (path === '/api/categories') return fakeCategories
            throw new Error('金额必须在 0 ~ 99999999 之间')
        })
        const wrapper = mountForm()
        await flushPromises()

        await wrapper.find('input[placeholder="金额"]').setValue('23.5')
        await wrapper.find('select').setValue('1')
        await wrapper.find('.form > button').trigger('click')
        await flushPromises()

        expect(wrapper.text()).toContain('金额必须在 0 ~ 99999999 之间')
        expect(wrapper.emitted('saved')).toBeFalsy()
    })
})
