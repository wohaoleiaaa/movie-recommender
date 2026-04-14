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
  gap: 16px;
  cursor: pointer;
}

.poster-shell {
  position: relative;
  aspect-ratio: 0.72;
  border-radius: 24px;
  overflow: hidden;
  background: linear-gradient(180deg, rgba(20, 107, 115, 0.14), rgba(12, 52, 59, 0.72));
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
  backdrop-filter: blur(16px);
  color: #fff8f0;
}

.rating-chip {
  top: 14px;
  left: 14px;
  display: grid;
  gap: 4px;
  padding: 10px 12px;
  border-radius: 16px;
  background: rgba(18, 29, 37, 0.56);
}

.rating-chip span,
.predict-chip {
  font-size: 12px;
}

.rating-chip strong {
  font-size: 20px;
  line-height: 1;
}

.predict-chip {
  right: 14px;
  bottom: 14px;
  padding: 9px 12px;
  border-radius: 999px;
  background: rgba(201, 109, 59, 0.85);
}

.movie-copy {
  display: grid;
  gap: 10px;
}

.movie-copy__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
}

.movie-copy__head h4 {
  margin: 0;
  font-size: 17px;
  line-height: 1.35;
}

.movie-copy__head span {
  color: var(--color-text-faint);
  font-size: 12px;
  white-space: nowrap;
}

.movie-genres {
  margin: 0;
  min-height: 40px;
  color: var(--color-text-soft);
  font-size: 14px;
  line-height: 1.5;
}

.meta-pill {
  display: inline-flex;
  align-items: center;
  min-height: 32px;
  padding: 7px 12px;
  border-radius: 999px;
  font-size: 12px;
}

.meta-pill--accent {
  background: rgba(201, 109, 59, 0.12);
  color: var(--color-primary-strong);
}

.meta-pill--soft {
  background: rgba(20, 107, 115, 0.1);
  color: var(--color-secondary);
}

.movie-card--compact .poster-shell {
  border-radius: 20px;
}
</style>
