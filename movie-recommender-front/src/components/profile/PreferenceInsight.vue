<template>
  <section class="preference-insight surface-panel">
    <div class="copy">
      <span class="eyebrow">兴趣画像</span>
      <h3>系统正在形成你的观影口味轮廓</h3>
      <p>{{ summary }}</p>
    </div>

    <div class="insight-grid">
      <div class="insight-card">
        <span>核心题材</span>
        <div class="pill-row">
          <span v-for="tag in topGenres" :key="tag" class="insight-pill">{{ tag }}</span>
        </div>
      </div>
      <div class="insight-card">
        <span>互动状态</span>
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
  gap: 18px;
  padding: 22px;
}

.copy {
  display: grid;
  gap: 10px;
}

.eyebrow {
  color: var(--color-primary);
  font-size: 12px;
  letter-spacing: 0.06em;
  font-weight: 600;
}

.copy h3 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 26px;
}

.copy p {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.7;
}

.insight-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.insight-card {
  display: grid;
  gap: 10px;
  padding: 16px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.78);
  border: 1px solid rgba(255, 255, 255, 0.84);
}

.insight-card span {
  color: var(--color-text-faint);
  font-size: 12px;
  letter-spacing: 0.06em;
}

.insight-card strong {
  font-size: 24px;
}

.insight-card p {
  margin: 0;
  color: var(--color-text-soft);
}

.insight-pill {
  display: inline-flex;
  align-items: center;
  padding: 6px 10px;
  border-radius: 999px;
  background: var(--color-primary-soft);
  color: var(--color-primary);
  font-size: 12px;
  font-weight: 500;
}

@media (max-width: 767px) {
  .insight-grid {
    grid-template-columns: 1fr;
  }
}
</style>
