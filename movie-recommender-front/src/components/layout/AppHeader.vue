<template>
  <header class="app-header surface-panel">
    <div class="brand-block">
      <div class="brand-mark">{{ brandMark }}</div>
      <div class="brand-copy">
        <span class="brand-label">{{ title }}</span>
        <h1>{{ subtitle }}</h1>
      </div>
    </div>

    <nav class="nav-strip">
      <button
        v-for="item in navItems"
        :key="item.path"
        type="button"
        class="nav-chip"
        :class="{ 'nav-chip--active': activePath === item.path, 'nav-chip--admin': item.path === '/admin' }"
        @click="go(item.path)"
      >
        {{ item.label }}
      </button>
    </nav>

    <div class="profile-block">
      <div class="profile-copy">
        <strong>{{ displayName }}</strong>
        <span>{{ user?.role === 1 ? '管理员账号' : '你的推荐档案已同步' }}</span>
      </div>
      <el-avatar class="profile-avatar" :size="42">{{ avatarText }}</el-avatar>
      <el-button type="primary" plain @click="$emit('logout')">退出登录</el-button>
    </div>
  </header>
</template>

<script setup>
/* eslint-env vue/setup-compiler-macros */
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  user: {
    type: Object,
    default: () => ({})
  },
  activePath: {
    type: String,
    default: ''
  },
  title: {
    type: String,
    default: '电影推荐'
  },
  subtitle: {
    type: String,
    default: '发现值得看的电影'
  }
})

defineEmits(['logout'])

const router = useRouter()

const brandMark = computed(() => {
  const title = (props.title || '').trim()
  const latin = title
    .replace(/[^A-Za-z]/g, '')
    .slice(0, 2)
    .toUpperCase()

  if (latin) return latin
  return title.slice(0, 2) || '荐影'
})

const displayName = computed(() => props.user?.nickname || props.user?.username || '未登录用户')
const avatarText = computed(() => displayName.value.slice(0, 1).toUpperCase())

const navItems = computed(() => {
  const base = [
    { path: '/home', label: '首页' },
    { path: '/all', label: '所有' },
    { path: '/recommend', label: '推荐' },
    { path: '/user-info', label: '我的' }
  ]

  if (props.user?.role === 1) {
    base.push({ path: '/admin', label: '运营后台' })
  }

  return base
})

const go = path => {
  if (path !== props.activePath) {
    router.push(path)
  }
}
</script>

<style scoped>
.app-header {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr) auto;
  align-items: center;
  gap: 20px;
  padding: 14px 20px;
}

.brand-block,
.profile-block {
  display: flex;
  align-items: center;
  gap: 16px;
}

.brand-mark {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  display: grid;
  place-items: center;
  background: linear-gradient(145deg, rgba(22, 107, 117, 0.95), rgba(16, 78, 86, 0.92));
  color: #f5fbfc;
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 700;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.2);
}

.brand-copy {
  display: grid;
  gap: 4px;
}

.brand-copy h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 22px;
  line-height: 1.1;
}

.brand-label {
  color: var(--color-text-faint);
  font-size: 12px;
  letter-spacing: 0.08em;
}

.nav-strip {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  flex-wrap: wrap;
}

.nav-chip {
  border: 0;
  padding: 9px 16px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.78);
  color: var(--color-text-soft);
  cursor: pointer;
  font-weight: 500;
  transition: transform 0.22s ease, background 0.22s ease, color 0.22s ease;
}

.nav-chip:hover {
  transform: translateY(-1px);
  color: var(--color-text);
}

.nav-chip--active {
  background: linear-gradient(135deg, rgba(22, 107, 117, 0.94), rgba(16, 78, 86, 0.92));
  color: #f5fbfc;
  box-shadow: 0 10px 22px rgba(16, 78, 86, 0.22);
}

.nav-chip--admin.nav-chip--active {
  background: linear-gradient(135deg, rgba(207, 124, 52, 0.94), rgba(178, 92, 32, 0.92));
}

.profile-block {
  justify-content: flex-end;
}

.profile-copy {
  display: grid;
  gap: 4px;
  text-align: right;
}

.profile-copy strong {
  font-size: 14px;
}

.profile-copy span {
  color: var(--color-text-faint);
  font-size: 12px;
}

.profile-avatar {
  background: linear-gradient(135deg, rgba(22, 107, 117, 0.88), rgba(18, 88, 96, 0.95));
  color: #fff;
  font-weight: 700;
}

@media (max-width: 1120px) {
  .app-header {
    grid-template-columns: 1fr;
    justify-items: start;
  }

  .nav-strip,
  .profile-block {
    width: 100%;
    justify-content: flex-start;
  }

  .profile-copy {
    text-align: left;
  }
}

@media (max-width: 767px) {
  .app-header {
    padding: 18px;
  }

  .brand-copy h1 {
    font-size: 20px;
  }

  .profile-block {
    flex-wrap: wrap;
  }
}
</style>
