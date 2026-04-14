<template>
  <section class="overview surface-panel">
    <div class="overview-copy">
      <span class="overview-eyebrow">{{ algorithm.label }}</span>
      <h3>{{ algorithm.title }}</h3>
      <p>{{ algorithm.description }}</p>
      <div class="signal-list">
        <RecommendationReasonTag v-for="signal in signals" :key="signal" :text="signal" />
      </div>
    </div>

    <div class="overview-metrics">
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
  </section>
</template>

<script setup>
/* eslint-env vue/setup-compiler-macros */
import { computed } from 'vue'
import RecommendationReasonTag from './RecommendationReasonTag.vue'

const props = defineProps({
  activeKey: {
    type: String,
    default: 'content'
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
  content: {
    label: 'Content Based',
    title: '围绕题材与内容特征的直觉型推荐',
    description: '系统会优先匹配你已经偏爱的题材、导演线索和影片类型，让冷启动阶段也能快速给出合理结果。'
  },
  collaborative: {
    label: 'Collaborative Filtering',
    title: '从相似用户群中借来新的灵感',
    description: '当评分样本逐渐积累，系统会寻找口味相近的观影人群，再把他们高分认可的电影推给你。'
  },
  svd: {
    label: 'Latent Factor',
    title: '用潜在因子捕捉隐含偏好',
    description: 'SVD 会把用户和电影映射到潜在特征空间，用预测分数寻找你尚未发现但大概率会喜欢的影片。'
  },
  hybrid: {
    label: 'Hybrid Engine',
    title: '融合内容、协同过滤与潜在因子的综合结果',
    description: '这是系统的主推荐通道，会综合可解释性和预测能力，尽量平衡新鲜度、相似度和命中率。'
  }
}

const algorithm = computed(() => algorithmMap[props.activeKey] || algorithmMap.hybrid)

const signals = computed(() => {
  const items = []

  if (props.ratedCount > 0) {
    items.push(`已纳入 ${props.ratedCount} 条评分信号`)
  }
  if (props.favoriteCount > 0) {
    items.push('收藏行为参与排序')
  }
  if (props.historyCount > 0) {
    items.push('浏览历史用于补充兴趣热度')
  }
  if (props.activeKey === 'hybrid') {
    items.push('当前使用融合排序输出')
  }

  return items.length > 0 ? items : ['当前样本不足，系统会优先回退到热门与内容相似推荐']
})
</script>

<style scoped>
.overview {
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) minmax(280px, 0.9fr);
  gap: 24px;
  padding: 26px;
}

.overview-copy {
  display: grid;
  gap: 12px;
}

.overview-eyebrow {
  color: var(--color-secondary);
  font-size: 12px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.overview-copy h3 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 30px;
  line-height: 1.1;
}

.overview-copy p {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.7;
}

.signal-list {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 8px;
}

.overview-metrics {
  display: grid;
  gap: 14px;
}

.metric-box {
  padding: 18px 20px;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.7);
}

.metric-box span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.metric-box strong {
  display: block;
  margin-top: 10px;
  font-size: 30px;
}

@media (max-width: 1024px) {
  .overview {
    grid-template-columns: 1fr;
  }
}
</style>
