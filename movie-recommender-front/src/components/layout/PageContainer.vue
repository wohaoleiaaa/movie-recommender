<!-- 文件说明：前端通用组件：PageContainer 组件，用于复用界面结构或业务片段。 -->
<template>
  <div class="page-container" :class="{ 'page-container--wide': wide }">
    <slot />
  </div>
</template>

<script setup>
/* eslint-env vue/setup-compiler-macros */
defineProps({
  wide: {
    type: Boolean,
    default: false
  }
})
</script>

<style scoped>
.page-container {
  width: min(100% - 32px, var(--page-width));
  margin: 0 auto;
  padding: 24px 0 40px;
}

.page-container--wide {
  width: min(100% - 32px, var(--page-width-wide));
}

@media (max-width: 767px) {
  .page-container,
  .page-container--wide {
    width: min(100% - 20px, var(--page-width-wide));
    padding-top: 16px;
  }
}
</style>
