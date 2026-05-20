<template>
  <div class="search-card">
    <div class="card-header">
      <h3 class="card-title">🔍 搜索结果</h3>
      <span class="result-count">{{ totalCount }} 条结果</span>
    </div>

    <div class="search-groups">
      <div
        v-for="(items, task) in results"
        :key="task"
        class="search-group animate-fade-in"
      >
        <div class="group-header" @click="toggleGroup(task)">
          <span class="group-arrow" :class="{ expanded: expandedGroups[task] }">›</span>
          <span class="group-task">{{ task }}</span>
          <span class="group-count">{{ items.length }} 条</span>
        </div>

        <transition name="fade">
          <div v-if="expandedGroups[task]" class="group-items">
            <div v-for="(item, idx) in items" :key="idx" class="search-item">
              <div class="item-header">
                <span class="item-index">{{ idx + 1 }}</span>
                <a :href="item.url" target="_blank" rel="noopener" class="item-title">{{ item.title }}</a>
              </div>
              <p class="item-content">{{ item.content }}</p>
              <div class="item-url">{{ item.url }}</div>
            </div>
          </div>
        </transition>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, computed } from 'vue'

const props = defineProps({
  results: { type: Object, default: () => ({}) },
})

const expandedGroups = reactive({})

const totalCount = computed(() => {
  return Object.values(props.results).reduce((sum, items) => sum + items.length, 0)
})

function toggleGroup(task) {
  expandedGroups[task] = !expandedGroups[task]
}
</script>

<style scoped>
.search-card {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 24px;
  box-shadow: var(--shadow);
  max-height: 600px;
  overflow-y: auto;
}

.search-card::-webkit-scrollbar {
  width: 4px;
}

.search-card::-webkit-scrollbar-track {
  background: transparent;
}

.search-card::-webkit-scrollbar-thumb {
  background: var(--border);
  border-radius: 2px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  position: sticky;
  top: -24px;
  background: var(--bg);
  padding: 24px 0 16px;
  margin-top: -24px;
  z-index: 1;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.result-count {
  font-size: 13px;
  color: var(--text-tertiary);
  background: var(--bg-tertiary);
  padding: 3px 10px;
  border-radius: 12px;
}

.search-groups {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.search-group {
  border: 1px solid var(--border-light);
  border-radius: var(--radius);
  overflow: hidden;
}

.group-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  background: var(--bg-secondary);
  cursor: pointer;
  transition: var(--transition);
  user-select: none;
}

.group-header:hover {
  background: var(--bg-tertiary);
}

.group-arrow {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-tertiary);
  transition: transform 0.2s ease;
  display: inline-block;
}

.group-arrow.expanded {
  transform: rotate(90deg);
}

.group-task {
  flex: 1;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.group-count {
  font-size: 12px;
  color: var(--text-tertiary);
  flex-shrink: 0;
}

.group-items {
  padding: 8px 14px 12px;
}

.search-item {
  padding: 10px 0;
  border-bottom: 1px solid var(--border-light);
}

.search-item:last-child {
  border-bottom: none;
}

.item-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.item-index {
  width: 20px;
  height: 20px;
  background: var(--primary-lighter);
  color: var(--primary);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 600;
  flex-shrink: 0;
}

.item-title {
  font-size: 14px;
  font-weight: 500;
  color: var(--primary);
  text-decoration: none;
  transition: var(--transition);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.item-title:hover {
  color: var(--primary-dark);
  text-decoration: underline;
}

.item-content {
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.6;
  margin-left: 28px;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
  word-break: break-word;
}

.item-url {
  font-size: 11px;
  color: var(--text-tertiary);
  margin-left: 28px;
  margin-top: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
