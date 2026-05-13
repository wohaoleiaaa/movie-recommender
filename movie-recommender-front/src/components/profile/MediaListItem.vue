<!-- 文件说明：前端通用组件：MediaListItem 组件，用于复用界面结构或业务片段。 -->
<template>
  <article class="media-item card-hover" @click="$emit('select', item)">
    <div class="media-poster">
      <img v-if="item.poster_url" :src="item.poster_url" :alt="item.title" />
      <div v-else class="media-placeholder">{{ placeholderText }}</div>
    </div>

    <div class="media-copy">
      <div class="media-copy__head">
        <h4>{{ item.title }}</h4>
        <span>{{ metaTime }}</span>
      </div>
      <p>{{ genreText }}</p>

      <div v-if="type === 'rating'" class="meta-row">
        <span>我的评分</span>
        <el-rate :model-value="Number(item.rating)" :max="10" allow-half disabled />
        <strong>{{ item.rating }}</strong>
      </div>
      <div v-else-if="type === 'favorite'" class="meta-row">
        <span>收藏状态</span>
        <strong>已收藏</strong>
      </div>
      <div v-else class="history-note">最近浏览</div>
    </div>
  </article>
</template>

<script setup>
/* eslint-env vue/setup-compiler-macros */
import { computed } from 'vue'

const props = defineProps({
  item: {
    type: Object,
    required: true
  },
  type: {
    type: String,
    default: 'rating'
  },
  metaTime: {
    type: String,
    default: ''
  }
})

defineEmits(['select'])

const placeholderText = computed(() => (props.item.title || '电影').slice(0, 2).toUpperCase())
const genreText = computed(() => {
  if (!props.item.genres) return '暂无类型信息'
  return props.item.genres.split('|').join(' · ')
})
</script>

<style scoped>
.media-item {
  display: grid;
  grid-template-columns: 84px minmax(0, 1fr);
  gap: 10px;
  padding: 10px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.76);
  border: 1px solid rgba(255, 255, 255, 0.8);
  cursor: pointer;
}

.media-poster {
  aspect-ratio: 0.68;
  border-radius: 10px;
  overflow: hidden;
  background: linear-gradient(135deg, rgba(20, 107, 115, 0.2), rgba(20, 107, 115, 0.78));
}

.media-poster img,
.media-placeholder {
  width: 100%;
  height: 100%;
}

.media-poster img {
  object-fit: cover;
  display: block;
}

.media-placeholder {
  display: grid;
  place-items: center;
  color: rgba(255, 255, 255, 0.82);
  font-family: var(--font-display);
  font-size: 20px;
}

.media-copy {
  display: grid;
  gap: 6px;
}

.media-copy__head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 10px;
}

.media-copy__head h4 {
  margin: 0;
  font-size: 15px;
  line-height: 1.35;
}

.media-copy__head span {
  color: var(--color-text-faint);
  font-size: 12px;
  white-space: nowrap;
}

.media-copy p,
.history-note {
  margin: 0;
  color: var(--color-text-soft);
  line-height: 1.45;
  font-size: 13px;
}

.meta-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.meta-row span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.meta-row strong {
  color: var(--color-primary-strong);
  font-size: 16px;
  font-weight: 600;
}

@media (max-width: 767px) {
  .media-item {
    grid-template-columns: 72px minmax(0, 1fr);
  }
}
</style>
