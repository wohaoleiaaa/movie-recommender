<!-- 文件说明：前端通用组件：MovieCard 组件，用于复用界面结构或业务片段。 -->
<template>
  <article class="movie-card card-hover" :class="`movie-card--${variant}`" @click="$emit('select', movie)">
    <div class="poster-shell">
      <img v-if="movie.poster_url" :src="movie.poster_url" :alt="movie.title" />
      <div v-else class="poster-placeholder">
        <span>{{ placeholderText }}</span>
      </div>
      <div class="rating-chip">
        <span>评分</span>
        <strong>{{ displayRating }}</strong>
      </div>
      <div v-if="predictText" class="predict-chip">{{ predictText }}</div>
    </div>

    <div class="movie-copy">
      <div class="movie-copy__head">
        <h4>{{ movie.title }}</h4>
        <span v-if="movie.release_date">{{ movie.release_date }}</span>
      </div>

      <p class="movie-genres">{{ genreText }}</p>

      <div class="pill-row">
        <span v-if="badge" class="meta-pill meta-pill--accent">{{ badge }}</span>
        <span v-if="reason" class="meta-pill meta-pill--soft">{{ reason }}</span>
      </div>
    </div>
  </article>
</template>

<script setup>
/* eslint-env vue/setup-compiler-macros */
import { computed } from 'vue'

const props = defineProps({
  movie: {
    type: Object,
    required: true
  },
  variant: {
    type: String,
    default: 'default'
  },
  badge: {
    type: String,
    default: ''
  },
  reason: {
    type: String,
    default: ''
  }
})

defineEmits(['select'])

const placeholderText = computed(() => (props.movie.title || 'Movie').slice(0, 2).toUpperCase())
const displayRating = computed(() => props.movie.avg_rating || '暂无')
const genreText = computed(() => {
  if (!props.movie.genres) return '暂无类型信息'
  return props.movie.genres.split('|').join(' · ')
})

const predictText = computed(() => {
  if (props.movie.predict_score == null) return ''
  return `预测 ${Number(props.movie.predict_score).toFixed(1)}`
})
</script>

<style scoped>
.movie-card {
  display: grid;
  gap: 12px;
  cursor: pointer;
}

.poster-shell {
  position: relative;
  aspect-ratio: 0.72;
  border-radius: 18px;
  overflow: hidden;
  background: linear-gradient(180deg, rgba(22, 107, 117, 0.14), rgba(16, 47, 54, 0.72));
  box-shadow: var(--shadow-card);
}

.poster-shell img,
.poster-placeholder {
  width: 100%;
  height: 100%;
}

.poster-shell img {
  object-fit: cover;
  display: block;
}

.poster-placeholder {
  display: grid;
  place-items: center;
  color: rgba(255, 255, 255, 0.84);
  font-family: var(--font-display);
  font-size: 32px;
  letter-spacing: 0.08em;
}

.rating-chip,
.predict-chip {
  position: absolute;
  backdrop-filter: blur(10px);
  color: #fff8f0;
}

.rating-chip {
  top: 12px;
  left: 12px;
  display: grid;
  gap: 4px;
  padding: 8px 10px;
  border-radius: 12px;
  background: rgba(18, 29, 37, 0.56);
}

.rating-chip span,
.predict-chip {
  font-size: 12px;
}

.rating-chip strong {
  font-size: 18px;
  line-height: 1;
}

.predict-chip {
  right: 12px;
  bottom: 12px;
  padding: 8px 10px;
  border-radius: 999px;
  background: rgba(207, 124, 52, 0.9);
}

.movie-copy {
  display: grid;
  gap: 8px;
  padding: 12px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid rgba(255, 255, 255, 0.82);
}

.movie-copy__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
}

.movie-copy__head h4 {
  margin: 0;
  font-size: 16px;
  line-height: 1.35;
}

.movie-copy__head span {
  color: var(--color-text-faint);
  font-size: 12px;
  white-space: nowrap;
}

.movie-genres {
  margin: 0;
  min-height: 38px;
  color: var(--color-text-soft);
  font-size: 13px;
  line-height: 1.5;
}

.meta-pill {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  padding: 6px 10px;
  border-radius: 999px;
  font-size: 11px;
}

.meta-pill--accent {
  background: var(--color-accent-soft);
  color: #9f571c;
}

.meta-pill--soft {
  background: var(--color-primary-soft);
  color: var(--color-primary);
}

.movie-card--compact .poster-shell {
  border-radius: 16px;
}
</style>
