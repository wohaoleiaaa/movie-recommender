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
  padding: 8px 12px;
  border-radius: 999px;
  background: rgba(20, 107, 115, 0.1);
  color: var(--color-secondary);
  font-size: 12px;
  font-weight: 600;
}
</style>
