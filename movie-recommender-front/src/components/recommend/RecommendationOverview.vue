<template>
  <section class="overview surface-panel">
    <div class="overview-copy">
      <span class="overview-eyebrow">推荐模式</span>
      <h3>{{ algorithm.title }}</h3>
      <p>{{ algorithm.description }}</p>
      <div class="signal-list">
        <RecommendationReasonTag v-for="signal in signals" :key="signal" :text="signal" />
      </div>
    </div>

    <div class="overview-metrics">
      <div class="metric-box metric-box--main">
        <span>当前策略</span>
        <strong>{{ algorithm.label }}</strong>
        <p>{{ algorithm.shortHint }}</p>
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
    label: '内容相似',
    title: '从你喜欢的题材继续扩展片单',
    description: '系统根据类型、关键词和内容相似度推片，适合先从熟悉风格往外探索。',
    shortHint: '适合冷启动和稳定扩展'
  },
  collaborative: {
    label: '相似用户',
    title: '参考同口味用户的高分选择',
    description: '会优先展示“和你偏好接近的人”也喜欢的电影，帮助你发现题材外的新片。',
    shortHint: '样本越多，命中率越稳定'
  },
  svd: {
    label: '潜在因子',
    title: '用模型预测你可能给高分的电影',
    description: 'SVD 会挖掘隐藏偏好，适合推荐你还没看过、但可能会喜欢的影片。',
    shortHint: '偏向预测能力与探索性'
  },
  hybrid: {
    label: '混合推荐',
    title: '综合口味、行为和模型分数的主推荐流',
    description: '融合内容相似、协同过滤和潜在因子，是默认推荐模式，兼顾稳定性和新鲜感。',
    shortHint: '日常使用优先推荐这一模式'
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
    items.push('浏览记录用于识别近期兴趣')
  }
  if (props.activeKey === 'hybrid') {
    items.push('当前使用融合排序输出')
  } else {
    items.push('可切换其他策略对比结果差异')
  }

  return items.length > 0 ? items : ['当前样本较少，系统会先用热门片和内容相似片辅助推荐']
})
</script>

<style scoped>
.overview {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(320px, 1fr);
  gap: 20px;
  padding: 22px;
}

.overview-copy {
  display: grid;
  gap: 10px;
}

.overview-eyebrow {
  color: var(--color-primary);
  font-size: 12px;
  letter-spacing: 0.06em;
  font-weight: 600;
}

.overview-copy h3 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 28px;
  line-height: 1.18;
}

.overview-copy p {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.65;
}

.signal-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 6px;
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
  padding: 14px 16px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.76);
  border: 1px solid rgba(255, 255, 255, 0.8);
}

.metric-box--main {
  background: linear-gradient(135deg, rgba(22, 107, 117, 0.94), rgba(16, 78, 86, 0.92));
  color: #f2fcfd;
}

.metric-box--main span {
  color: rgba(242, 252, 253, 0.74);
}

.metric-box--main strong {
  margin-top: 8px;
  font-size: 22px;
}

.metric-box--main p {
  margin: 6px 0 0;
  color: rgba(242, 252, 253, 0.84);
  font-size: 12px;
  line-height: 1.5;
}

.metric-box span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.metric-box strong {
  display: block;
  margin-top: 6px;
  font-size: 24px;
}

@media (max-width: 1024px) {
  .overview {
    grid-template-columns: 1fr;
  }

  .metric-row {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 767px) {
  .metric-row {
    grid-template-columns: 1fr;
  }
}
</style>
