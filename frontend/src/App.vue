<template>
  <div class="app-layout">
    <AppHeader />
    <main class="main-content">
      <div class="container">
        <QueryInput
          :is-analyzing="state.isAnalyzing"
          @submit="handleSubmit"
          @stop="handleStop"
        />

        <transition name="fade">
          <div v-if="state.isAnalyzing || state.completed" class="analysis-panel">
            <div class="two-column">
              <div class="column column-left">
                <WorkflowTimeline
                  :steps="STEPS"
                  :statuses="state.stepStatuses"
                  :current-step="state.currentStep"
                  :discovered-competitors="state.discoveredCompetitors"
                  :dimensions="state.dimensions"
                  :tasks="state.tasks"
                />

                <transition name="fade">
                  <AgentTimeline
                    v-if="state.executionLogs.length"
                    :logs="state.executionLogs"
                  />
                </transition>
              </div>

              <div class="column column-right">
                <transition name="fade">
                  <SearchResults
                    v-if="hasSearchResults"
                    :results="state.searchResults"
                  />
                </transition>

                <transition name="fade">
                  <EvidencePanel
                    v-if="hasClaims"
                    :claims="state.extractedClaims"
                    :verification-results="state.verificationResults"
                  />
                </transition>

                <transition name="fade">
                  <AnalysisView
                    v-if="hasAnalysisData"
                    :final-report="state.finalReport"
                    :extracted-claims="state.extractedClaims"
                    :verification-results="state.verificationResults"
                    :verified-claims="state.verifiedClaims"
                    :reviewed-claims="state.reviewedClaims"
                  />
                </transition>
              </div>
            </div>

            <transition name="fade">
              <div v-if="state.completed && state.reportId" class="result-banner animate-fade-in">
                <div class="result-banner-inner">
                  <div class="result-icon">✅</div>
                  <div class="result-info">
                    <h3>分析完成</h3>
                    <p>{{ state.competitors.join(' vs ') }} 竞品分析报告已生成</p>
                  </div>
                  <a :href="'/report/' + state.reportId" target="_blank" class="btn-primary">
                    查看完整报告 →
                  </a>
                </div>
              </div>
            </transition>

            <transition name="fade">
              <div v-if="state.error" class="error-banner animate-fade-in">
                <span class="error-icon">⚠️</span>
                <span>{{ state.error }}</span>
              </div>
            </transition>
          </div>
        </transition>
      </div>
    </main>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useAnalysis } from './composables/useAnalysis.js'
import AppHeader from './components/AppHeader.vue'
import QueryInput from './components/QueryInput.vue'
import WorkflowTimeline from './components/WorkflowTimeline.vue'
import AgentTimeline from './components/AgentTimeline.vue'
import SearchResults from './components/SearchResults.vue'
import EvidencePanel from './components/EvidencePanel.vue'
import AnalysisView from './components/AnalysisView.vue'

const { state, STEPS, startAnalysis, stopAnalysis } = useAnalysis()

const hasSearchResults = computed(() => Object.keys(state.searchResults).length > 0)

const hasClaims = computed(() => state.extractedClaims.length > 0)

const hasAnalysisData = computed(() =>
  state.finalReport || state.extractedClaims.length > 0
)

function handleSubmit(payload) {
  startAnalysis(payload)
}

function handleStop() {
  stopAnalysis()
}
</script>

<style scoped>
.app-layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.main-content {
  flex: 1;
  padding: 24px 0 48px;
}

.container {
  max-width: 1400px;
  margin: 0 auto;
  padding: 0 24px;
}

.analysis-panel {
  margin-top: 24px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.two-column {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  align-items: start;
}

.column {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

@media (max-width: 960px) {
  .two-column {
    grid-template-columns: 1fr;
  }
}

.result-banner {
  background: var(--success-light);
  border: 1px solid var(--success);
  border-radius: var(--radius-md);
  padding: 20px 24px;
}

.result-banner-inner {
  display: flex;
  align-items: center;
  gap: 16px;
}

.result-icon {
  font-size: 28px;
}

.result-info {
  flex: 1;
}

.result-info h3 {
  font-size: 16px;
  font-weight: 600;
  color: #065f46;
  margin-bottom: 2px;
}

.result-info p {
  font-size: 14px;
  color: #047857;
}

.btn-primary {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 10px 24px;
  background: var(--primary);
  color: white;
  border-radius: var(--radius);
  font-size: 14px;
  font-weight: 500;
  text-decoration: none;
  transition: var(--transition);
  white-space: nowrap;
}

.btn-primary:hover {
  background: var(--primary-dark);
  transform: translateY(-1px);
  box-shadow: var(--shadow-md);
}

.error-banner {
  display: flex;
  align-items: center;
  gap: 10px;
  background: var(--error-light);
  border: 1px solid var(--error);
  border-radius: var(--radius-md);
  padding: 16px 20px;
  font-size: 14px;
  color: #991b1b;
}

.error-icon {
  font-size: 18px;
}
</style>
