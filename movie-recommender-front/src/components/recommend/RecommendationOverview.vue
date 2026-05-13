<!-- 文件说明：前端通用组件：RecommendationOverview 组件，用于复用界面结构或业务片段。 -->
<template>
  <section class="overview surface-panel">
    <div class="overview-copy">
      <h3>{{ algorithm.title }}</h3>
      <p>{{ algorithm.description }}</p>
    </div>

    <div class="overview-metrics">
      <div class="metric-box metric-box--main">
        <strong>{{ algorithm.label }}</strong>
      </div>

      <div class="metric-row">
        <div class="metric-box">
          <span>评分样本</span>
          <strong class="mono-data">{{ ratedCount }}</strong>
        </div>
        <div class="metric-box">
          <span>收藏样本</span>
          <strong class="mono-data">{{ favoriteCount }}</strong>
        </div>
        <div class="metric-box">
          <span>浏览轨迹</span>
          <strong class="mono-data">{{ historyCount }}</strong>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
/* eslint-env vue/setup-compiler-macros */
import { computed } from 'vue'

const props = defineProps({
  activeKey: {
    type: String,
    default: 'hybrid'
  },
  ratedCount: {
    type: Number,
    default: 0
  },
  favoriteCount: {
    type: Number,
    default: 0
  },
  historyCount: {
    type: Number,
    default: 0
  }
})

const algorithmMap = {
  hybrid: {
    label: '互动数据',
    title: '猜你喜欢',
    description: '根据你的评分、收藏和浏览记录整理。'
  },
  content: {
    label: '内容相似',
    title: '按内容相似推荐',
    description: '优先展示和你近期偏好接近的电影。'
  },
  collaborative: {
    label: '相似用户',
    title: '按相似用户推荐',
    description: '参考与你口味接近用户的高分选择。'
  },
  svd: {
    label: '潜在因子',
    title: '按潜在兴趣推荐',
    description: '探索你可能会喜欢但还没看过的电影。'
  }
}

const algorithm = computed(() => algorithmMap[props.activeKey] || algorithmMap.hybrid)
</script>

<style scoped>
.overview {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(320px, 1fr);
  gap: 16px;
  padding: 18px;
}

.overview-copy {
  display: grid;
  align-content: center;
  gap: 8px;
}

.overview-copy h3 {
  margin: 0;
  font-family: var(--font-display);
  font-size: clamp(34px, 2.6vw, 48px);
  line-height: 1.12;
}

.overview-copy p {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.55;
}

.overview-metrics {
  display: grid;
  gap: 10px;
}

.metric-row {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.metric-box {
  padding: 12px 14px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.76);
  border: 1px solid rgba(255, 255, 255, 0.84);
}

.metric-box--main {
  background: linear-gradient(135deg, rgba(22, 107, 117, 0.94), rgba(16, 78, 86, 0.92));
  color: #f2fcfd;
}

.metric-box--main strong {
  display: block;
  font-size: 34px;
  line-height: 1.12;
}

.metric-box span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.metric-box strong {
  display: block;
  margin-top: 6px;
  font-size: 26px;
}

@media (max-width: 1024px) {
  .overview {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 767px) {
  .metric-row {
    grid-template-columns: 1fr;
  }
}
</style>
