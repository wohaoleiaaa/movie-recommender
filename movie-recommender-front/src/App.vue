<template>
  <div class="app-shell">
    <div class="app-shell__glow app-shell__glow--left"></div>
    <div class="app-shell__glow app-shell__glow--right"></div>
    <div class="app-shell__content">
      <router-view v-slot="{ Component }">
        <component v-if="Component" :is="Component" :key="$route.fullPath" />
        <div v-if="!Component" class="route-fallback">页面加载中...</div>
      </router-view>
    </div>
  </div>
</template>

<script setup>
</script>

<style scoped>
.app-shell {
  position: relative;
  min-height: 100vh;
  overflow: hidden;
  isolation: isolate;
}

.app-shell__glow {
  position: fixed;
  width: 360px;
  height: 360px;
  border-radius: 50%;
  filter: blur(60px);
  pointer-events: none;
  opacity: 0.56;
  z-index: 0;
}

.app-shell__glow--left {
  top: -120px;
  left: -80px;
  background: rgba(242, 184, 75, 0.26);
}

.app-shell__glow--right {
  top: 160px;
  right: -120px;
  background: rgba(20, 107, 115, 0.18);
}

.app-shell__content {
  position: relative;
  z-index: 1;
}

.route-fallback {
  min-height: 100vh;
  display: grid;
  place-items: center;
  color: rgba(31, 35, 40, 0.7);
  font-size: 14px;
}
</style>
