<template>
  <section class="profile-summary surface-panel">
    <div class="profile-summary__hero">
      <el-avatar :size="80" class="profile-avatar">{{ avatarText }}</el-avatar>
      <div>
        <span class="profile-eyebrow">个人档案</span>
        <h3>{{ user.nickname || user.username }}</h3>
        <p>{{ user.role === 1 ? '管理员账号' : '推荐系统用户' }}</p>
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

    <el-button type="primary" plain @click="$emit('edit')">编辑昵称</el-button>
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
  gap: 16px;
  padding: 20px;
}

.profile-summary__hero {
  display: flex;
  align-items: center;
  gap: 18px;
}

.profile-avatar {
  background: linear-gradient(135deg, rgba(22, 107, 117, 0.95), rgba(16, 78, 86, 0.92));
  color: #fff;
  font-size: 26px;
  font-weight: 700;
}

.profile-eyebrow {
  color: var(--color-primary);
  font-size: 12px;
  font-weight: 600;
}

.profile-summary h3 {
  margin: 4px 0;
  font-family: var(--font-display);
  font-size: 24px;
}

.profile-summary p {
  margin: 0;
  color: var(--color-text-soft);
}

.profile-facts {
  display: grid;
  gap: 12px;
  margin: 0;
}

.profile-facts div {
  display: grid;
  gap: 6px;
}

.profile-facts dt {
  color: var(--color-text-faint);
  font-size: 12px;
  letter-spacing: 0.04em;
}

.profile-facts dd {
  margin: 0;
  font-size: 15px;
}

.profile-tag {
  display: inline-flex;
  align-items: center;
  padding: 6px 10px;
  border-radius: 999px;
  background: rgba(22, 107, 117, 0.1);
  color: var(--color-primary);
  font-size: 12px;
  font-weight: 500;
}
</style>
