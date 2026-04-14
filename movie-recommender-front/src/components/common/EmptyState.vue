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
  gap: 12px;
  padding: 48px 18px;
  text-align: center;
}

.empty-mark {
  width: 64px;
  height: 64px;
  border-radius: 22px;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, rgba(20, 107, 115, 0.12), rgba(201, 109, 59, 0.16));
  color: var(--color-secondary);
  font-family: var(--font-display);
  font-size: 24px;
  font-weight: 700;
}

.empty-state h4 {
  margin: 0;
  font-size: 20px;
}

.empty-state p {
  margin: 0;
  max-width: 44ch;
  color: var(--color-text-soft);
  line-height: 1.7;
}
</style>
