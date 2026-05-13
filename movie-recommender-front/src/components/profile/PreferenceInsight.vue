<!-- 文件说明：前端通用组件：PreferenceInsight 组件，用于复用界面结构或业务片段。 -->
<template>
  <section class="preference-insight surface-panel">
    <div class="copy">
      <h3>你的喜好</h3>
      <p>{{ summary }}</p>
    </div>

    <div class="insight-grid">
      <div class="insight-card">
        <span>偏好标签</span>
        <div class="pill-row">
          <span v-for="tag in topGenres" :key="tag" class="insight-pill">{{ tag }}</span>
        </div>
      </div>
      <div class="insight-card">
        <span>当前状态</span>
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
  gap: 12px;
  padding: 16px 18px;
}

.copy {
  display: grid;
  gap: 6px;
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
  line-height: 1.5;
}

.insight-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.insight-card {
  display: grid;
  gap: 8px;
  padding: 12px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.78);
  border: 1px solid rgba(255, 255, 255, 0.84);
}

.insight-card span {
  color: var(--color-text-faint);
  font-size: 12px;
  letter-spacing: 0.04em;
}

.insight-card strong {
  font-size: 20px;
  font-weight: 600;
}

.insight-card p {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.5;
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
