<script setup>
// 根组件现在只做一件事：渲染当前路由对应的页面
// 页面级组件从 components/ 移到了 views/（约定：views=路由页面，components=可复用部件）
</script>

<template>
    <router-view />
</template>
