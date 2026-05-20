<template>
  <div class="workflow-card">
    <div class="card-header">
      <h3 class="card-title">🤖 Agent 工作流</h3>
      <span v-if="currentStep" class="current-label">当前：{{ stepNameMap[currentStep] || currentStep }}</span>
    </div>

    <div class="timeline">
      <div
        v-for="(step, index) in steps"
        :key="step.key"
        class="timeline-step"
        :class="[statuses[step.key] || 'pending']"
      >
        <div class="step-connector" v-if="index > 0">
          <div class="connector-line" :class="{ active: isStepActive(index) }"></div>
        </div>

        <div class="step-node">
          <div class="node-circle">
            <span v-if="statuses[step.key] === 'done'" class="check-icon">✓</span>
            <span v-else-if="statuses[step.key] === 'running'" class="pulse-icon">{{ step.icon }}</span>
            <span v-else class="step-emoji">{{ step.icon }}</span>
          </div>
          <div class="step-info">
            <div class="step-name">{{ step.name }}</div>
            <div class="step-desc">{{ step.desc }}</div>
          </div>
        </div>

        <transition name="fade">
          <div v-if="step.key === 'competitor_finder' && statuses.competitor_finder === 'done' && discoveredCompetitors.length" class="step-detail animate-fade-in">
            <div class="detail-tags">
              <span class="detail-label">发现竞品：</span>
              <span v-for="c in discoveredCompetitors" :key="c" class="tag-competitor">{{ c }}</span>
            </div>
          </div>
        </transition>

        <transition name="fade">
          <div v-if="step.key === 'planner' && statuses.planner === 'done'" class="step-detail animate-fade-in">
            <div class="detail-tags" v-if="dimensions.length">
              <span class="detail-label">分析维度：</span>
              <span v-for="d in dimensions.slice(0, 5)" :key="d" class="tag-dimension">{{ d }}</span>
              <span v-if="dimensions.length > 5" class="tag-more">+{{ dimensions.length - 5 }}</span>
            </div>
            <div class="detail-tags" v-if="tasks.length">
              <span class="detail-label">搜索任务：</span>
              <span class="tag-task-count">{{ tasks.length }} 个任务</span>
            </div>
          </div>
        </transition>
      </div>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  steps: Array,
  statuses: Object,
  currentStep: String,
  discoveredCompetitors: { type: Array, default: () => [] },
  dimensions: { type: Array, default: () => [] },
  tasks: { type: Array, default: () => [] },
})

const stepNameMap = {
  competitor_finder: '竞品发现',
  planner: '任务规划',
  search: '信息搜索',
  analysis: '竞品分析',
  verifier: '结果验证',
  review: '结果审核',
  report: '报告生成',
}

function isStepActive(index) {
  const step = props.steps[index]
  return props.statuses[step.key] === 'done' || props.statuses[step.key] === 'running'
}
</script>

<style scoped>
.workflow-card {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 24px;
  box-shadow: var(--shadow);
  overflow: hidden;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.current-label {
  font-size: 13px;
  color: var(--primary);
  font-weight: 500;
  background: var(--primary-lighter);
  padding: 4px 12px;
  border-radius: 20px;
}

.timeline {
  display: flex;
  flex-direction: column;
  gap: 0;
}

.timeline-step {
  position: relative;
  padding: 0 0 4px;
}

.timeline-step:last-child {
  padding-bottom: 0;
}

.step-connector {
  position: relative;
  height: 20px;
  margin-left: 17px;
}

.connector-line {
  width: 2px;
  height: 100%;
  background: var(--border);
  transition: background 0.3s ease;
}

.connector-line.active {
  background: var(--primary);
}

.step-node {
  display: flex;
  align-items: center;
  gap: 14px;
}

.node-circle {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  flex-shrink: 0;
  transition: var(--transition);
  border: 2px solid var(--border);
  background: var(--bg);
}

.timeline-step.pending .node-circle {
  border-color: var(--border);
  color: var(--text-tertiary);
}

.timeline-step.running .node-circle {
  border-color: var(--primary);
  background: var(--primary-lighter);
  color: var(--primary);
  animation: pulseBlue 1.5s ease-in-out infinite;
}

.timeline-step.done .node-circle {
  border-color: var(--success);
  background: var(--success-light);
  color: var(--success);
}

@keyframes pulseBlue {
  0%, 100% {
    box-shadow: 0 0 0 0 rgba(37, 99, 235, 0.4);
  }
  50% {
    box-shadow: 0 0 0 8px rgba(37, 99, 235, 0);
  }
}

.check-icon {
  font-size: 16px;
  font-weight: 700;
}

.pulse-icon {
  font-size: 14px;
}

.step-emoji {
  font-size: 14px;
}

.step-info {
  flex: 1;
  min-width: 0;
}

.step-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.timeline-step.pending .step-name {
  color: var(--text-tertiary);
}

.step-desc {
  font-size: 12px;
  color: var(--text-tertiary);
  margin-top: 1px;
}

.step-detail {
  margin-top: 10px;
  margin-left: 50px;
}

.detail-tags {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  margin-bottom: 6px;
}

.detail-tags:last-child {
  margin-bottom: 0;
}

.detail-label {
  font-size: 12px;
  color: var(--text-tertiary);
  font-weight: 500;
}

.tag-competitor {
  display: inline-block;
  padding: 3px 10px;
  background: var(--primary-lighter);
  color: var(--primary-dark);
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
}

.tag-dimension {
  display: inline-block;
  padding: 3px 10px;
  background: var(--warning-light);
  color: #92400e;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
}

.tag-task-count {
  display: inline-block;
  padding: 3px 10px;
  background: var(--bg-tertiary);
  color: var(--text-secondary);
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
}

.tag-more {
  font-size: 12px;
  color: var(--text-tertiary);
}
</style>
