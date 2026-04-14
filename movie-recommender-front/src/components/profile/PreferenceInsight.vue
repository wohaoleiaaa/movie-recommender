<template>
  <section class="preference-insight surface-panel">
    <div class="copy">
      <span class="eyebrow">Preference Insight</span>
      <h3>系统正在如何理解你的偏好</h3>
      <p>{{ summary }}</p>
    </div>

    <div class="insight-grid">
      <div class="insight-card">
        <span>高频题材</span>
        <div class="pill-row">
          <span v-for="tag in topGenres" :key="tag" class="insight-pill">{{ tag }}</span>
        </div>
      </div>
      <div class="insight-card">
        <span>活跃度状态</span>
        <strong>{{ activityLevel }}</strong>
        <p>{{ activityHint }}</p>
      </div>
    </div>
  </section>
</template>

<script setup>
/* eslint-env vue/setup-compiler-macros */
defineProps({
  topGenres: {
    type: Array,
    default: () => []
  },
  summary: {
    type: String,
    default: ''
  },
  activityLevel: {
    type: String,
    default: ''
  },
  activityHint: {
    type: String,
    default: ''
  }
})
</script>

<style scoped>
.preference-insight {
  display: grid;
  gap: 22px;
  padding: 28px;
}

.copy {
  display: grid;
  gap: 10px;
}

.eyebrow {
  color: var(--color-secondary);
  font-size: 12px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.copy h3 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 28px;
}

.copy p {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.7;
}

.insight-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.insight-card {
  display: grid;
  gap: 12px;
  padding: 20px;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.68);
}

.insight-card span {
  color: var(--color-text-faint);
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.insight-card strong {
  font-size: 28px;
}

.insight-card p {
  margin: 0;
  color: var(--color-text-soft);
}

.insight-pill {
  display: inline-flex;
  align-items: center;
  padding: 8px 12px;
  border-radius: 999px;
  background: rgba(201, 109, 59, 0.1);
  color: var(--color-primary-strong);
  font-size: 12px;
  font-weight: 600;
}

@media (max-width: 767px) {
  .insight-grid {
    grid-template-columns: 1fr;
  }
}
</style>
