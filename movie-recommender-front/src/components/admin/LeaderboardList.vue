<template>
  <div class="leaderboard">
    <article
      v-for="(item, index) in items"
      :key="item.movie_id || item.title || index"
      class="leaderboard-item"
      :class="{ 'leaderboard-item--top': index < 3 }"
    >
      <div class="leaderboard-rank">{{ index + 1 }}</div>
      <div class="leaderboard-copy">
        <h4>{{ item.title }}</h4>
        <p>{{ genreText(item.genres) }}</p>
      </div>
      <div class="leaderboard-metrics">
        <span>评分 {{ item.avg_rating || '暂无' }}</span>
        <span>{{ item.rating_count || 0 }} 人评分</span>
        <span>{{ item.view_count || 0 }} 次浏览</span>
      </div>
    </article>
  </div>
</template>

<script setup>
/* eslint-env vue/setup-compiler-macros */
defineProps({
  items: {
    type: Array,
    default: () => []
  }
})

const genreText = genres => {
  if (!genres) return '暂无类型信息'
  return genres.split('|').join(' · ')
}
</script>

<style scoped>
.leaderboard {
  display: grid;
  gap: 14px;
}

.leaderboard-item {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 16px;
  padding: 18px 20px;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.68);
}

.leaderboard-item--top {
  background: linear-gradient(135deg, rgba(255, 247, 233, 0.96), rgba(255, 255, 255, 0.88));
  border: 1px solid rgba(242, 184, 75, 0.24);
}

.leaderboard-rank {
  width: 44px;
  height: 44px;
  border-radius: 14px;
  display: grid;
  place-items: center;
  background: rgba(20, 107, 115, 0.12);
  color: var(--color-secondary);
  font-family: var(--font-display);
  font-size: 18px;
  font-weight: 700;
}

.leaderboard-copy h4,
.leaderboard-copy p,
.leaderboard-metrics {
  margin: 0;
}

.leaderboard-copy {
  display: grid;
  gap: 6px;
}

.leaderboard-copy h4 {
  font-size: 17px;
}

.leaderboard-copy p {
  color: var(--color-text-soft);
}

.leaderboard-metrics {
  display: grid;
  justify-items: end;
  gap: 6px;
  color: var(--color-text-faint);
  font-size: 13px;
}

@media (max-width: 767px) {
  .leaderboard-item {
    grid-template-columns: 1fr;
    justify-items: start;
  }

  .leaderboard-metrics {
    justify-items: start;
  }
}
</style>
