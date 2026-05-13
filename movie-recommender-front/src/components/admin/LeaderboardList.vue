<!-- 文件说明：前端通用组件：LeaderboardList 组件，用于复用界面结构或业务片段。 -->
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
  gap: 10px;
}

.leaderboard-item {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.74);
  border: 1px solid rgba(16, 47, 54, 0.06);
}

.leaderboard-item--top {
  background: linear-gradient(135deg, rgba(235, 247, 249, 0.96), rgba(255, 255, 255, 0.9));
  border: 1px solid rgba(22, 107, 117, 0.18);
}

.leaderboard-rank {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  background: rgba(22, 107, 117, 0.14);
  color: var(--color-secondary);
  font-family: var(--font-display);
  font-size: 15px;
  font-weight: 700;
}

.leaderboard-copy h4,
.leaderboard-copy p,
.leaderboard-metrics {
  margin: 0;
}

.leaderboard-copy {
  display: grid;
  gap: 3px;
}

.leaderboard-copy h4 {
  font-size: 15px;
}

.leaderboard-copy p {
  color: var(--color-text-soft);
  font-size: 13px;
}

.leaderboard-metrics {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  justify-items: end;
  gap: 6px 10px;
  color: var(--color-text-faint);
  font-size: 12px;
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
