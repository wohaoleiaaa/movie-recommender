<template>
  <section class="profile-summary surface-panel">
    <div class="profile-summary__hero">
      <el-avatar :size="80" class="profile-avatar">{{ avatarText }}</el-avatar>
      <div>
        <h3>{{ user.nickname || user.username }}</h3>
        <p>{{ user.role === 1 ? '管理员账户' : '个性化推荐用户' }}</p>
      </div>
    </div>

    <dl class="profile-facts">
      <div>
        <dt>用户名</dt>
        <dd>{{ user.username || '未设置' }}</dd>
      </div>
      <div>
        <dt>邮箱</dt>
        <dd>{{ user.email || '未设置' }}</dd>
      </div>
      <div>
        <dt>注册时间</dt>
        <dd>{{ createTime || '未知' }}</dd>
      </div>
    </dl>

    <div class="pill-row">
      <span v-for="tag in tags" :key="tag" class="profile-tag">{{ tag }}</span>
    </div>

    <el-button type="primary" @click="$emit('edit')">编辑昵称</el-button>
  </section>
</template>

<script setup>
/* eslint-env vue/setup-compiler-macros */
import { computed } from 'vue'

const props = defineProps({
  user: {
    type: Object,
    default: () => ({})
  },
  createTime: {
    type: String,
    default: ''
  },
  tags: {
    type: Array,
    default: () => []
  }
})

defineEmits(['edit'])

const avatarText = computed(() => (props.user.nickname || props.user.username || 'U').slice(0, 1).toUpperCase())
</script>

<style scoped>
.profile-summary {
  display: grid;
  gap: 22px;
  padding: 28px;
}

.profile-summary__hero {
  display: flex;
  align-items: center;
  gap: 18px;
}

.profile-avatar {
  background: linear-gradient(135deg, rgba(20, 107, 115, 0.95), rgba(201, 109, 59, 0.92));
  color: #fff;
  font-size: 28px;
  font-weight: 700;
}

.profile-summary h3 {
  margin: 0 0 6px;
  font-family: var(--font-display);
  font-size: 28px;
}

.profile-summary p {
  margin: 0;
  color: var(--color-text-soft);
}

.profile-facts {
  display: grid;
  gap: 16px;
  margin: 0;
}

.profile-facts div {
  display: grid;
  gap: 6px;
}

.profile-facts dt {
  color: var(--color-text-faint);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.profile-facts dd {
  margin: 0;
  font-size: 15px;
}

.profile-tag {
  display: inline-flex;
  align-items: center;
  padding: 8px 12px;
  border-radius: 999px;
  background: rgba(20, 107, 115, 0.08);
  color: var(--color-secondary);
  font-size: 12px;
  font-weight: 600;
}
</style>
