<!-- 文件说明：前端通用组件：PreferenceEditor 组件，用于复用界面结构或业务片段。 -->
<template>
  <div class="preference-editor">
    <section class="preference-group">
      <div class="preference-copy">
        <span>喜欢的电影类型</span>
        <p>可多选。先告诉我们你更感兴趣的题材，推荐会更快稳定下来。</p>
      </div>

      <div v-if="genreOptions.length" class="genre-grid">
        <button
          v-for="genre in genreOptions"
          :key="genre"
          type="button"
          class="genre-chip"
          :class="{ 'genre-chip--active': selectedGenres.includes(genre) }"
          :disabled="disabled"
          @click="toggleGenre(genre)"
        >
          {{ genre }}
        </button>
      </div>

      <div v-else class="preference-empty">正在加载类型选项...</div>
    </section>

    <section class="preference-group">
      <div class="preference-copy">
        <span>你更偏向哪类电影？</span>
        <p>{{ eraHintText }}</p>
      </div>

      <div class="era-grid">
        <button
          v-for="option in eraOptions"
          :key="option.value"
          type="button"
          class="era-card"
          :class="{ 'era-card--active': selectedEraPreference === option.value }"
          :disabled="disabled"
          @click="updateEraPreference(option.value)"
        >
          <strong>{{ option.label }}</strong>
          <span>{{ option.description }}</span>
        </button>
      </div>
    </section>
  </div>
</template>

<script>
export default {
  name: 'PreferenceEditor'
}
</script>

<script setup>
import { computed, defineEmits, defineProps } from 'vue'
import { buildEraHintText } from '../../utils/preference'

const props = defineProps({
  modelValue: {
    type: Object,
    default: () => ({
      preferred_genres_list: [],
      era_preference: 'all'
    })
  },
  genreOptions: {
    type: Array,
    default: () => []
  },
  eraRule: {
    type: Object,
    default: () => ({})
  },
  disabled: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue'])

const selectedGenres = computed(() => props.modelValue?.preferred_genres_list || [])
const selectedEraPreference = computed(() => props.modelValue?.era_preference || 'all')
const eraHintText = computed(() => buildEraHintText(props.eraRule))

const eraOptions = [
  {
    value: 'new',
    label: '更喜欢近年的新电影',
    description: '会更优先推荐近几年上映的内容'
  },
  {
    value: 'old',
    label: '更喜欢经典老电影',
    description: '会更优先推荐经典年份和口碑作品'
  },
  {
    value: 'all',
    label: '都可以',
    description: '不额外偏向某个年代，保持更均衡的推荐'
  }
]

const updateModelValue = nextValue => {
  emit('update:modelValue', {
    ...props.modelValue,
    ...nextValue
  })
}

const toggleGenre = genre => {
  const genreSet = new Set(selectedGenres.value)
  if (genreSet.has(genre)) {
    genreSet.delete(genre)
  } else {
    genreSet.add(genre)
  }

  const nextGenres = [...genreSet]

  updateModelValue({
    preferred_genres_list: nextGenres,
    preferred_genres: nextGenres.join('|')
  })
}

const updateEraPreference = eraPreference => {
  updateModelValue({
    era_preference: eraPreference
  })
}
</script>

<style scoped>
.preference-editor {
  display: grid;
  gap: 18px;
}

.preference-group {
  display: grid;
  gap: 12px;
}

.preference-copy {
  display: grid;
  gap: 4px;
}

.preference-copy span {
  color: var(--color-primary-strong);
  font-size: 16px;
  font-weight: 700;
}

.preference-copy p {
  margin: 0;
  color: var(--color-text-soft);
  font-size: 13px;
  line-height: 1.7;
}

.genre-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.genre-chip,
.era-card {
  border: 0;
  cursor: pointer;
  transition: transform 0.2s ease, box-shadow 0.2s ease, background 0.2s ease, color 0.2s ease;
}

.genre-chip:disabled,
.era-card:disabled {
  cursor: not-allowed;
  opacity: 0.65;
}

.genre-chip {
  min-height: 40px;
  padding: 0 16px;
  border-radius: 999px;
  background: rgba(22, 107, 117, 0.08);
  color: var(--color-primary-strong);
  font-size: 14px;
  font-weight: 700;
}

.genre-chip:hover,
.era-card:hover {
  transform: translateY(-1px);
}

.genre-chip--active {
  background: linear-gradient(135deg, rgba(22, 107, 117, 0.92), rgba(24, 137, 149, 0.88));
  color: #f6ffff;
  box-shadow: 0 12px 24px rgba(22, 107, 117, 0.18);
}

.era-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.era-card {
  display: grid;
  gap: 8px;
  min-height: 132px;
  padding: 16px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.72);
  color: var(--color-text);
  text-align: left;
  box-shadow: inset 0 0 0 1px rgba(22, 107, 117, 0.08);
}

.era-card strong {
  font-size: 16px;
  line-height: 1.5;
}

.era-card span {
  color: var(--color-text-soft);
  font-size: 13px;
  line-height: 1.7;
}

.era-card--active {
  background: linear-gradient(135deg, rgba(22, 107, 117, 0.14), rgba(255, 255, 255, 0.96));
  box-shadow: inset 0 0 0 1px rgba(22, 107, 117, 0.18), 0 14px 28px rgba(22, 107, 117, 0.12);
}

.preference-empty {
  color: var(--color-text-faint);
  font-size: 13px;
}

@media (max-width: 900px) {
  .era-grid {
    grid-template-columns: 1fr;
  }
}
</style>
