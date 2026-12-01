<script setup>
// 首页占位：验证"路由守卫放行了带令牌的用户"
// 登录功能接入后，这里会展示记账列表
</script>

<template>
    <div class="home">
        <h1>💰 记账本</h1>
        <p>守卫通过，这是受保护的首页（M2 将在这里展示账目列表）</p>
    </div>
</template>

<style scoped>
.home { max-width: 600px; margin: 40px auto; text-align: center; }
</style>
