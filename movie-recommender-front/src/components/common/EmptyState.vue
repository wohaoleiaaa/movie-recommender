<!-- 文件说明：前端通用组件：EmptyState 组件，用于复用界面结构或业务片段。 -->
<template>
  <div class="empty-state">
    <div class="empty-mark">{{ mark }}</div>
    <h4>{{ title }}</h4>
    <p>{{ description }}</p>
    <el-button v-if="actionText" type="primary" @click="$emit('action')">{{ actionText }}</el-button>
  </div>
</template>

<script setup>
/* eslint-env vue/setup-compiler-macros */
defineProps({
  mark: {
    type: String,
    default: '...'
  },
  title: {
    type: String,
    default: '暂无数据'
  },
  description: {
    type: String,
    default: ''
  },
  actionText: {
    type: String,
    default: ''
  }
})

defineEmits(['action'])
</script>

<style scoped>
.empty-state {
  display: grid;
  justify-items: center;
  gap: 10px;
  padding: 42px 18px;
  text-align: center;
}

.empty-mark {
  width: 54px;
  height: 54px;
  border-radius: 14px;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, rgba(22, 107, 117, 0.14), rgba(207, 124, 52, 0.18));
  color: var(--color-primary);
  font-family: var(--font-display);
  font-size: 20px;
  font-weight: 700;
}

.empty-state h4 {
  margin: 0;
  font-size: 18px;
}

.empty-state p {
  margin: 0;
  max-width: 44ch;
  color: var(--color-text-soft);
  line-height: 1.7;
}
</style>
