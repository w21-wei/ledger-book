// 路由配置：Vue Router 4（配合 Vue3 Composition API 的标准写法）
// 两个页面：/ 登录后才能进的首页，/login 登录页
// 守卫逻辑：没有令牌访问受保护页 → 踢回 /login；已登录去 /login → 送回 /
import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import LoginView from '../views/LoginView.vue'

const router = createRouter({
    history: createWebHistory(),
    routes: [
        { path: '/', name: 'home', component: HomeView },
        { path: '/login', name: 'login', component: LoginView },
        { path: '/:pathMatch(.*)*', redirect: '/' },  // 未知地址一律回首页
    ],
})

// 登录守卫：每次跳转前都会经过这里
router.beforeEach((to) => {
    const hasToken = !!localStorage.getItem('token')
    if (to.name !== 'login' && !hasToken) return { name: 'login' }  // 没令牌 → 去登录
    if (to.name === 'login' && hasToken) return { name: 'home' }    // 已登录 → 别停在登录页
})

export default router
