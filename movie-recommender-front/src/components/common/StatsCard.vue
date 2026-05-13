<!-- 文件说明：前端通用组件：StatsCard 组件，用于复用界面结构或业务片段。 -->
<template>
  <div class="stats-card card-hover" :class="`stats-card--${tone}`">
    <div class="stats-card__icon">
      <slot name="icon" />
    </div>
    <div class="stats-card__copy">
      <span>{{ title }}</span>
      <strong class="mono-data">{{ value }}</strong>
      <p>{{ hint }}</p>
    </div>
  </div>
</template>

<script setup>
/* eslint-env vue/setup-compiler-macros */
defineProps({
  title: {
    type: String,
    required: true
  },
  value: {
    type: [String, Number],
    default: 0
  },
  hint: {
    type: String,
    default: ''
  },
  tone: {
    type: String,
    default: 'primary'
  }
})
</script>

<style scoped>
.stats-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px;
  background: rgba(249, 252, 253, 0.9);
  border: 1px solid rgba(255, 255, 255, 0.82);
  border-radius: 14px;
  box-shadow: 0 8px 24px rgba(19, 35, 56, 0.08);
}

.stats-card__icon {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.03em;
}

.stats-card--primary .stats-card__icon {
  background: linear-gradient(135deg, rgba(22, 107, 117, 0.95), rgba(16, 78, 86, 0.9));
}

.stats-card--secondary .stats-card__icon {
  background: linear-gradient(135deg, rgba(58, 89, 101, 0.95), rgba(42, 72, 81, 0.9));
}

.stats-card--accent .stats-card__icon {
  background: linear-gradient(135deg, rgba(207, 124, 52, 0.95), rgba(178, 92, 32, 0.9));
}

.stats-card--success .stats-card__icon {
  background: linear-gradient(135deg, rgba(47, 143, 91, 0.95), rgba(27, 111, 64, 0.9));
}

.stats-card__copy {
  display: grid;
  gap: 4px;
}

.stats-card__copy span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.stats-card__copy strong {
  font-size: 24px;
  line-height: 1;
}

.stats-card__copy p {
  margin: 0;
  color: var(--color-text-soft);
  font-size: 12px;
}
</style>
