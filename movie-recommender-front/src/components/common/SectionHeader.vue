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
  margin-bottom: 22px;
}

.copy {
  display: grid;
  gap: 8px;
}

.eyebrow {
  color: var(--color-secondary);
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.copy h3 {
  margin: 0;
  font-family: var(--font-display);
  font-size: clamp(22px, 2vw, 30px);
  line-height: 1.05;
}

.copy p {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.6;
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
