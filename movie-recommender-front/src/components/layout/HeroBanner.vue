<!-- 文件说明：前端通用组件：HeroBanner 组件，用于复用界面结构或业务片段。 -->
<template>
  <section class="hero-banner surface-panel">
    <div class="hero-copy">
      <span class="hero-eyebrow">{{ eyebrow }}</span>
      <h2>{{ title }}</h2>
      <p>{{ description }}</p>

      <div class="hero-actions">
        <slot name="actions" />
      </div>

      <div class="hero-metrics">
        <div v-for="item in metrics" :key="item.label" class="hero-metric">
          <strong class="mono-data">{{ item.value }}</strong>
          <span>{{ item.label }}</span>
        </div>
      </div>
    </div>

    <div class="hero-aside">
      <slot name="aside" />
    </div>
  </section>
</template>

<script setup>
/* eslint-env vue/setup-compiler-macros */
defineProps({
  eyebrow: {
    type: String,
    default: 'Hybrid Recommendation System'
  },
  title: {
    type: String,
    default: ''
  },
  description: {
    type: String,
    default: ''
  },
  metrics: {
    type: Array,
    default: () => []
  }
})
</script>

<style scoped>
.hero-banner {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(320px, 0.95fr);
  gap: 24px;
  padding: 28px;
  overflow: hidden;
  position: relative;
}

.hero-banner::before {
  content: '';
  position: absolute;
  inset: 0;
  background:
    radial-gradient(circle at 12% 16%, rgba(22, 107, 117, 0.14), transparent 28%),
    radial-gradient(circle at 84% 24%, rgba(207, 124, 52, 0.12), transparent 24%);
  pointer-events: none;
}

.hero-copy,
.hero-aside {
  position: relative;
  z-index: 1;
}

.hero-copy {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.hero-eyebrow {
  display: inline-flex;
  align-self: flex-start;
  padding: 6px 12px;
  border-radius: 999px;
  background: rgba(22, 107, 117, 0.1);
  color: var(--color-primary);
  font-size: 12px;
  letter-spacing: 0.08em;
}

.hero-copy h2 {
  margin: 0;
  max-width: 14ch;
  font-family: var(--font-display);
  font-size: clamp(30px, 3.5vw, 46px);
  line-height: 1.04;
}

.hero-copy p {
  margin: 0;
  max-width: 56ch;
  color: var(--color-text-soft);
  font-size: 15px;
  line-height: 1.72;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.hero-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  margin-top: auto;
}

.hero-metric {
  padding: 14px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.78);
  border: 1px solid rgba(255, 255, 255, 0.68);
}

.hero-metric strong {
  display: block;
  margin-bottom: 6px;
  font-size: 24px;
}

.hero-metric span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.hero-aside {
  min-height: 100%;
}

@media (max-width: 1024px) {
  .hero-banner {
    grid-template-columns: 1fr;
  }

  .hero-copy h2 {
    max-width: none;
  }
}

@media (max-width: 767px) {
  .hero-banner {
    padding: 24px;
  }

  .hero-metrics {
    grid-template-columns: 1fr;
  }
}
</style>
