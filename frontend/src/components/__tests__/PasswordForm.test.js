// PasswordForm 组件测试：三层校验的前端部分 + 与 api 层的交互
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import PasswordForm from '../PasswordForm.vue'

const { apiMock } = vi.hoisted(() => ({ apiMock: vi.fn() }))
vi.mock('../../api', () => ({ api: apiMock }))

beforeEach(() => {
    apiMock.mockReset()
    apiMock.mockResolvedValue({ message: '密码修改成功，下次登录请使用新密码' })
})

function mountForm() {
    return mount(PasswordForm)
}

async function fillAndSubmit(wrapper, oldPw = 'oldpass123', newPw = 'newpass456') {
    const inputs = wrapper.findAll('input')
    await inputs[0].setValue(oldPw)
    await inputs[1].setValue(newPw)
    await inputs[2].setValue(newPw)
    await wrapper.find('button').trigger('click')
    await flushPromises()
}

describe('PasswordForm 组件', () => {
    it('三次校验前拦截：两次新密码不一致时不发请求', async () => {
        const wrapper = mountForm()
        const inputs = wrapper.findAll('input')
        await inputs[0].setValue('oldpass123')
        await inputs[1].setValue('newpass456')
        await inputs[2].setValue('different!')
        await wrapper.find('button').trigger('click')

        expect(wrapper.text()).toContain('两次输入的新密码不一致')
        expect(apiMock).not.toHaveBeenCalled()
    })

    it('新密码与旧密码相同：前端直接拦截', async () => {
        const wrapper = mountForm()
        await fillAndSubmit(wrapper, 'samepass1', 'samepass1')

        expect(wrapper.text()).toContain('新密码不能与旧密码相同')
        expect(apiMock).not.toHaveBeenCalled()
    })

    it('合法提交：PUT /api/auth/password，成功后清空表单并广播 done', async () => {
        const wrapper = mountForm()
        await fillAndSubmit(wrapper)

        expect(apiMock).toHaveBeenCalledWith('/api/auth/password', {
            method: 'PUT',
            body: { old_password: 'oldpass123', new_password: 'newpass456' },
        })
        expect(wrapper.findAll('input')[0].element.value).toBe('')   // 已清空
        expect(wrapper.text()).toContain('密码修改成功')
        expect(wrapper.emitted('done')).toBeTruthy()
    })

    it('后端报错（如旧密码不正确）：显示错误，不广播 done', async () => {
        apiMock.mockRejectedValue(new Error('旧密码不正确'))
        const wrapper = mountForm()
        await fillAndSubmit(wrapper)

        expect(wrapper.text()).toContain('旧密码不正确')
        expect(wrapper.emitted('done')).toBeFalsy()
    })

    it('点取消：广播 cancel', async () => {
        const wrapper = mountForm()
        await wrapper.findAll('button')[1].trigger('click')
        expect(wrapper.emitted('cancel')).toBeTruthy()
    })
})
