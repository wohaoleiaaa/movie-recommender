<!-- 文件说明：前端通用组件：ProfileSummary 组件，用于复用界面结构或业务片段。 -->
<template>
  <section class="profile-summary surface-panel">
    <div class="profile-summary__hero">
      <el-avatar :size="74" class="profile-avatar">{{ avatarText }}</el-avatar>
      <div>
        <h3>{{ user.nickname || user.username }}</h3>
        <p>{{ user.role === 1 ? '管理员账户' : '推荐系统用户' }}</p>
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

const avatarText = computed(() => (props.user.nickname || props.user.username || '我').slice(0, 1).toUpperCase())
</script>

<style scoped>
.profile-summary {
  display: grid;
  gap: 14px;
  padding: 16px;
}

.profile-summary__hero {
  display: flex;
  align-items: center;
  gap: 14px;
}

.profile-avatar {
  background: linear-gradient(135deg, rgba(22, 107, 117, 0.95), rgba(16, 78, 86, 0.92));
  color: #fff;
  font-size: 24px;
  font-weight: 700;
}

.profile-summary h3 {
  margin: 0 0 4px;
  font-family: var(--font-base);
  font-size: 20px;
  font-weight: 600;
}

.profile-summary p {
  margin: 0;
  color: var(--color-text-soft);
  font-size: 13px;
}

.profile-facts {
  display: grid;
  gap: 10px;
  margin: 0;
}

.profile-facts div {
  display: grid;
  gap: 4px;
}

.profile-facts dt {
  color: var(--color-text-faint);
  font-size: 12px;
  letter-spacing: 0.04em;
}

.profile-facts dd {
  margin: 0;
  font-size: 14px;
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
