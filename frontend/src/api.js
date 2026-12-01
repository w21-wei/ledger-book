// 统一 API 请求层：所有 fetch 都走这里，好处——
// 1. 令牌头不用每个组件手写
// 2. 401（令牌过期）统一踢回登录页
// 3. 错误统一抛 Error(message)，组件里 try/catch 一行搞定
export async function api(path, { method = 'GET', body } = {}) {
    const token = localStorage.getItem('token')
    const res = await fetch(path, {
        method,
        headers: {
            'Content-Type': 'application/json',
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: body !== undefined ? JSON.stringify(body) : undefined,
    })
    if (res.status === 401) {
        localStorage.clear()
        location.href = '/login'   // 令牌过期/无效 → 回登录页重来
        throw new Error('登录已过期')
    }
    const data = await res.json().catch(() => ({}))
    if (!res.ok) throw new Error(data.error || `请求失败 (${res.status})`)
    return data
}
