// LoginView 页面测试。
// 新知识点一：mock vue-router —— useRouter() 返回假的 push，断言"跳转意图"而非真跳转
// 新知识点二：localStorage 是跨用例的真实状态，beforeEach 里必须 clear
// 新知识点三：用"永不 resolve 的 Promise"制造 pending，测试按钮禁用（busy）状态
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import LoginView from '../../views/LoginView.vue'

const { apiMock, pushMock } = vi.hoisted(() => ({ apiMock: vi.fn(), pushMock: vi.fn() }))
vi.mock('../../api', () => ({ api: apiMock }))
vi.mock('vue-router', () => ({ useRouter: () => ({ push: pushMock }) }))

beforeEach(() => {
    localStorage.clear()
    apiMock.mockReset()
    pushMock.mockReset()
})

function mountView() {
    return mount(LoginView)
}

describe('LoginView 页面', () => {
    it('默认登录模式，可切换到注册再切回', async () => {
        const wrapper = mountView()
        expect(wrapper.text()).toContain('登录')

        await wrapper.find('button.switch').trigger('click')
        expect(wrapper.text()).toContain('注册')
        expect(wrapper.text()).toContain('已有账号？去登录')

        await wrapper.find('button.switch').trigger('click')
        expect(wrapper.text()).toContain('没有账号？去注册')
    })

    it('登录成功：POST /api/auth/login，令牌写入 localStorage，跳转首页', async () => {
        apiMock.mockResolvedValue({ token: 'jwt-abc', username: 'alice' })
        const wrapper = mountView()

        await wrapper.find('input[placeholder="用户名"]').setValue('alice')
        await wrapper.find('input[placeholder="密码"]').setValue('secret123')
        await wrapper.find('.login > button').trigger('click')   // 第一个是提交按钮
        await flushPromises()

        expect(apiMock).toHaveBeenCalledWith('/api/auth/login', {
            method: 'POST',
            body: { username: 'alice', password: 'secret123' },
        })
        expect(localStorage.getItem('token')).toBe('jwt-abc')     // 守卫检查的键
        expect(localStorage.getItem('username')).toBe('alice')
        expect(pushMock).toHaveBeenCalledWith('/')
    })

    it('登录失败：显示后端错误，不写令牌不跳转', async () => {
        apiMock.mockRejectedValue(new Error('用户名或密码错误'))
        const wrapper = mountView()

        await wrapper.find('input[placeholder="用户名"]').setValue('alice')
        await wrapper.find('input[placeholder="密码"]').setValue('wrong')
        await wrapper.find('.login > button').trigger('click')
        await flushPromises()

        expect(wrapper.text()).toContain('用户名或密码错误')
        expect(localStorage.getItem('token')).toBeNull()
        expect(pushMock).not.toHaveBeenCalled()
    })

    it('请求进行中：按钮禁用（busy 防连点）', async () => {
        apiMock.mockReturnValue(new Promise(() => {}))   // 永不 resolve，模拟网络挂起
        const wrapper = mountView()

        const submit = wrapper.find('.login > button')
        await submit.trigger('click')
        expect(submit.attributes('disabled')).toBeDefined()
        expect(wrapper.text()).toContain('请稍候...')
    })
})
