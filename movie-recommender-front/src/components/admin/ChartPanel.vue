<template>
  <section class="chart-panel surface-panel">
    <div class="chart-panel__head">
      <div>
        <span class="eyebrow">{{ eyebrow }}</span>
        <h3>{{ title }}</h3>
      </div>
      <p>{{ subtitle }}</p>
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
  gap: 22px;
  padding: 28px;
}

.chart-panel__head {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
}

.chart-panel__head h3 {
  margin: 4px 0 0;
  font-family: var(--font-display);
  font-size: 28px;
}

.chart-panel__head p {
  margin: 0;
  max-width: 32ch;
  color: var(--color-text-soft);
  line-height: 1.7;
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
