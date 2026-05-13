<!-- 文件说明：前端通用组件：RecommendationReasonTag 组件，用于复用界面结构或业务片段。 -->
<template>
  <span class="reason-tag">{{ text }}</span>
</template>

<script setup>
/* eslint-env vue/setup-compiler-macros */
defineProps({
  text: {
    type: String,
    required: true
  }
})
</script>

<style scoped>
.reason-tag {
  display: inline-flex;
  align-items: center;
  padding: 6px 10px;
  border-radius: 999px;
  background: var(--color-primary-soft);
  color: var(--color-primary);
  font-size: 11px;
  font-weight: 500;
}
</style>
