<template>
  <div class="agent-timeline-card">
    <div class="card-header">
      <h3 class="card-title">📋 执行日志</h3>
      <span v-if="dedupedLogs.length" class="log-count">{{ dedupedLogs.length }} 条</span>
    </div>

    <div ref="scrollContainer" class="log-container">
      <div v-if="!dedupedLogs.length" class="empty-state">
        <span class="empty-icon">📋</span>
        <p>等待执行日志...</p>
      </div>

      <div
        v-for="(log, idx) in dedupedLogs"
        :key="idx"
        class="log-item animate-fade-in"
      >
        <div class="log-dot" :class="logClass(log)"></div>
        <div class="log-content">
          <span class="log-time">{{ formatTime(log.timestamp) }}</span>
          <span class="log-agent">{{ agentLabel(log.agent || log.step || '') }}</span>
          <span class="log-action">{{ log.action || log.message || log.description || '' }}</span>
          <span v-if="log.detail" class="log-detail">{{ log.detail }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick } from 'vue'

const props = defineProps({
  logs: { type: Array, default: () => [] },
})

const scrollContainer = ref(null)

const dedupedLogs = computed(() => {
  const seen = new Set()
  const result = []
  for (const log of props.logs) {
    const key = `${log.agent || log.step || ''}-${log.action || log.message || ''}-${log.detail || ''}`
    if (!seen.has(key)) {
      seen.add(key)
      result.push(log)
    }
  }
  return result
})

function formatTime(timestamp) {
  if (!timestamp) return '--:--:--'
  if (/^\d{2}:\d{2}:\d{2}$/.test(timestamp)) return timestamp
  try {
    const date = new Date(timestamp)
    if (isNaN(date.getTime())) return '--:--:--'
    const h = String(date.getHours()).padStart(2, '0')
    const m = String(date.getMinutes()).padStart(2, '0')
    const s = String(date.getSeconds()).padStart(2, '0')
    return `${h}:${m}:${s}`
  } catch {
    return '--:--:--'
  }
}

function agentLabel(agent) {
  const labels = {
    competitor_finder: '竞品发现',
    planner: '任务规划',
    search: '信息搜索',
    analysis: '竞品分析',
    verifier: '结果验证',
    review: '结果审核',
    report: '报告生成',
  }
  return labels[agent] || agent
}

function logClass(log) {
  const action = log.action || ''
  if (action === 'error') return 'dot-error'
  return ''
}

watch(() => props.logs.length, async () => {
  await nextTick()
  if (scrollContainer.value) {
    scrollContainer.value.scrollTop = scrollContainer.value.scrollHeight
  }
})
</script>

<style scoped>
.agent-timeline-card {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 24px;
  box-shadow: var(--shadow);
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.log-count {
  font-size: 13px;
  color: var(--text-tertiary);
  background: var(--bg-tertiary);
  padding: 3px 10px;
  border-radius: 12px;
}

.log-container {
  max-height: 360px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 0;
  padding-right: 4px;
}

.log-container::-webkit-scrollbar {
  width: 4px;
}

.log-container::-webkit-scrollbar-track {
  background: transparent;
}

.log-container::-webkit-scrollbar-thumb {
  background: var(--border);
  border-radius: 2px;
}

.empty-state {
  text-align: center;
  padding: 32px 20px;
  color: var(--text-tertiary);
}

.empty-icon {
  font-size: 28px;
  display: block;
  margin-bottom: 8px;
}

.empty-state p {
  font-size: 14px;
}

.log-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 8px 0;
  border-bottom: 1px solid var(--border-light);
  position: relative;
}

.log-item:last-child {
  border-bottom: none;
}

.log-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--primary);
  margin-top: 6px;
  flex-shrink: 0;
}

.dot-error {
  background: var(--error);
}

.log-content {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: baseline;
  gap: 8px;
  flex-wrap: wrap;
}

.log-time {
  font-family: 'SF Mono', 'Cascadia Code', 'Fira Code', 'Consolas', monospace;
  font-size: 12px;
  color: var(--text-tertiary);
  flex-shrink: 0;
}

.log-agent {
  font-size: 12px;
  font-weight: 600;
  color: var(--primary);
  background: var(--primary-lighter);
  padding: 1px 8px;
  border-radius: 10px;
  flex-shrink: 0;
}

.log-action {
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.5;
  word-break: break-word;
}

.log-detail {
  font-size: 12px;
  color: var(--text-tertiary);
  word-break: break-word;
}
</style>
