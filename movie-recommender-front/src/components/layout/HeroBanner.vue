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
  grid-template-columns: minmax(0, 1.4fr) minmax(320px, 0.9fr);
  gap: 28px;
  padding: 34px;
  overflow: hidden;
  position: relative;
}

.hero-banner::before {
  content: '';
  position: absolute;
  inset: 0;
  background:
    radial-gradient(circle at 14% 18%, rgba(242, 184, 75, 0.18), transparent 24%),
    radial-gradient(circle at 82% 28%, rgba(20, 107, 115, 0.14), transparent 22%);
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
  gap: 18px;
}

.hero-eyebrow {
  display: inline-flex;
  align-self: flex-start;
  padding: 8px 12px;
  border-radius: 999px;
  background: rgba(20, 107, 115, 0.1);
  color: var(--color-secondary);
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.hero-copy h2 {
  margin: 0;
  max-width: 12ch;
  font-family: var(--font-display);
  font-size: clamp(34px, 4vw, 54px);
  line-height: 0.96;
}

.hero-copy p {
  margin: 0;
  max-width: 56ch;
  color: var(--color-text-soft);
  font-size: 16px;
  line-height: 1.7;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
}

.hero-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  margin-top: auto;
}

.hero-metric {
  padding: 18px;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.66);
  border: 1px solid rgba(255, 255, 255, 0.52);
}

.hero-metric strong {
  display: block;
  margin-bottom: 8px;
  font-size: 28px;
}

.hero-metric span {
  color: var(--color-text-faint);
  font-size: 13px;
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
