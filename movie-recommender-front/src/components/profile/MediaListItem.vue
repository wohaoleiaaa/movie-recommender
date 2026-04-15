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

      <div v-if="type === 'rating'" class="rating-row">
        <span>我的评分</span>
        <el-rate :model-value="Number(item.rating)" :max="10" allow-half disabled />
        <strong>{{ item.rating }}</strong>
      </div>
      <div v-else class="history-note">
        最近浏览会继续影响系统对你短期兴趣的判断。
      </div>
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
  grid-template-columns: 110px minmax(0, 1fr);
  gap: 14px;
  padding: 14px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.76);
  border: 1px solid rgba(255, 255, 255, 0.8);
  cursor: pointer;
}

.media-poster {
  aspect-ratio: 0.7;
  border-radius: 12px;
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
  font-size: 24px;
}

.media-copy {
  display: grid;
  gap: 10px;
}

.media-copy__head {
  display: flex;
  justify-content: space-between;
  gap: 16px;
}

.media-copy__head h4 {
  margin: 0;
  font-size: 16px;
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
  line-height: 1.6;
}

.rating-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
}

.rating-row span {
  color: var(--color-text-faint);
  font-size: 13px;
}

.rating-row strong {
  color: var(--color-primary-strong);
  font-size: 18px;
}

@media (max-width: 767px) {
  .media-item {
    grid-template-columns: 1fr;
  }

  .media-poster {
    max-height: 220px;
  }

  .media-copy__head {
    flex-direction: column;
  }
}
</style>
