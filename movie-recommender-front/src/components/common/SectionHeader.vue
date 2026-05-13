<!-- 文件说明：前端通用组件：SectionHeader 组件，用于复用界面结构或业务片段。 -->
<template>
  <div class="section-header">
    <div class="copy">
      <span v-if="eyebrow" class="eyebrow">{{ eyebrow }}</span>
      <h3>{{ title }}</h3>
      <p v-if="subtitle">{{ subtitle }}</p>
    </div>
    <div v-if="$slots.action" class="action">
      <slot name="action" />
    </div>
  </div>
</template>

<script setup>
/* eslint-env vue/setup-compiler-macros */
defineProps({
  eyebrow: {
    type: String,
    default: ''
  },
  title: {
    type: String,
    required: true
  },
  subtitle: {
    type: String,
    default: ''
  }
})
</script>

<style scoped>
.section-header {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 18px;
}

.copy {
  display: grid;
  gap: 8px;
}

.eyebrow {
  color: var(--color-primary);
  font-size: 12px;
  letter-spacing: 0.06em;
  font-weight: 600;
}

.copy h3 {
  margin: 0;
  font-family: var(--font-base);
  font-size: clamp(18px, 1.45vw, 24px);
  line-height: 1.2;
  font-weight: 500;
  color: var(--color-primary-strong);
}

.copy p {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.65;
  max-width: 66ch;
}

.action {
  display: flex;
  align-items: center;
  gap: 12px;
}

@media (max-width: 767px) {
  .section-header {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
