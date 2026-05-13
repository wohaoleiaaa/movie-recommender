<!-- 文件说明：前端通用组件：ChartPanel 组件，用于复用界面结构或业务片段。 -->
<template>
  <section class="chart-panel surface-panel">
    <div class="chart-panel__head">
      <div>
        <span v-if="eyebrow" class="eyebrow">{{ eyebrow }}</span>
        <h3>{{ title }}</h3>
      </div>
      <p v-if="subtitle">{{ subtitle }}</p>
    </div>
    <slot />
  </section>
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
.chart-panel {
  display: grid;
  gap: 14px;
  padding: 20px;
}

.chart-panel__head {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
}

.chart-panel__head h3 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 24px;
  color: var(--color-primary-strong);
}

.chart-panel__head p {
  margin: 0;
  max-width: 28ch;
  color: var(--color-text-soft);
  line-height: 1.55;
  font-size: 13px;
}

.eyebrow {
  color: var(--color-secondary);
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

@media (max-width: 767px) {
  .chart-panel__head {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
