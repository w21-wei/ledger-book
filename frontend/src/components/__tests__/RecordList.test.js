// RecordList 组件测试：纯展示 + 广播（StudentList 的同套路巩固）
import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import RecordList from '../RecordList.vue'

const fakeRecords = [
    { id: 1, amount: 23.5,  kind: 'expense', note: '午餐', spent_on: '2026-12-01', category: '餐饮', category_id: 1 },
    { id: 2, amount: 5000,  kind: 'income',  note: '',      spent_on: '2026-12-02', category: '工资', category_id: 3 },
]

describe('RecordList 组件', () => {
    it('每条账目渲染一行；收入带 + 号绿色、支出带 - 号红色', () => {
        const wrapper = mount(RecordList, { props: { records: fakeRecords } })
        const rows = wrapper.findAll('tbody tr')
        expect(rows.length).toBe(2)

        expect(rows[0].find('td.expense').text()).toBe('-23.50')
        expect(rows[1].find('td.income').text()).toBe('+5000.00')
        expect(rows[1].text()).toContain('—')        // 空备注显示破折号
    })

    it('点改：广播 edit 事件并携带整行数据（含 category_id 供表单回填）', async () => {
        const wrapper = mount(RecordList, { props: { records: fakeRecords } })
        await wrapper.findAll('.edit-btn')[1].trigger('click')
        expect(wrapper.emitted('edit')[0]).toEqual([fakeRecords[1]])
        expect(wrapper.emitted('edit')[0][0].category_id).toBe(3)
    })

    it('点删：广播 remove 事件并携带 id', async () => {
        const wrapper = mount(RecordList, { props: { records: fakeRecords } })
        await wrapper.findAll('.del-btn')[0].trigger('click')
        expect(wrapper.emitted('remove')[0]).toEqual([1])
    })
})
