<template>
  <div class="analysis-card">
    <div class="card-header">
      <h3 class="card-title">📊 分析报告</h3>
      <div class="tab-group">
        <button
          class="tab-btn"
          :class="{ active: activeTab === 'report' }"
          @click="activeTab = 'report'"
        >
          综合报告
        </button>
        <button
          class="tab-btn"
          :class="{ active: activeTab === 'claims' }"
          @click="activeTab = 'claims'"
        >
          Claims详情
        </button>
      </div>
    </div>

    <div v-if="activeTab === 'report'" class="report-preview animate-fade-in">
      <div v-if="finalReport" class="markdown-body" v-html="renderedReport"></div>
      <div v-else class="empty-state">
        <span class="empty-icon">📝</span>
        <p>报告生成中...</p>
      </div>
    </div>

    <div v-else class="claims-detail animate-fade-in">
      <div v-if="allClaimsWithEvidence.length" class="claims-list">
        <div
          v-for="(claim, idx) in allClaimsWithEvidence"
          :key="idx"
          class="claim-card"
        >
          <div class="claim-header">
            <span class="claim-competitor">{{ claim.competitor || claim.competitor_name || '未分类' }}</span>
            <span v-if="claim.dimension" class="claim-dimension">{{ claim.dimension }}</span>
            <span
              class="verification-badge"
              :class="verificationClass(claim.verification_status)"
            >
              {{ verificationLabel(claim.verification_status, claim.verification_score) }}
            </span>
          </div>
          <div class="claim-statement">{{ claim.statement || claim.claim || claim.content }}</div>
          <div v-if="claim.confidence != null || claim.verification_score != null" class="confidence-row">
            <span class="confidence-label">置信度</span>
            <div class="confidence-bar">
              <div
                class="confidence-fill"
                :style="{ width: (getConfidenceValue(claim) * 100) + '%' }"
                :class="confidenceClass(getConfidenceValue(claim))"
              ></div>
            </div>
            <span class="confidence-value">{{ Math.round(getConfidenceValue(claim) * 100) }}%</span>
          </div>
          <div v-if="getEvidenceSources(claim).length" class="claim-evidence">
            <div class="evidence-label">证据来源：</div>
            <div
              v-for="(source, sIdx) in getEvidenceSources(claim)"
              :key="sIdx"
              class="evidence-source"
            >
              <a
                v-if="source.source_url || source.url"
                :href="source.source_url || source.url"
                target="_blank"
                rel="noopener"
                class="source-link"
              >{{ source.source_title || source.title || '来源' }} ↗</a>
              <span v-else class="source-text">{{ source.source_title || source.title || '来源' }}</span>
              <span v-if="source.quote || source.snippet" class="source-quote">"{{ (source.quote || source.snippet).substring(0, 120) }}{{ (source.quote || source.snippet).length > 120 ? '...' : '' }}"</span>
            </div>
          </div>
        </div>
      </div>
      <div v-else class="empty-state">
        <span class="empty-icon">🔍</span>
        <p>暂无Claims数据</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { marked } from 'marked'

marked.setOptions({
  breaks: true,
  gfm: true,
})

const props = defineProps({
  finalReport: { type: String, default: '' },
  extractedClaims: { type: Array, default: () => [] },
  verificationResults: { type: Array, default: () => [] },
  verifiedClaims: { type: Array, default: () => [] },
  reviewedClaims: { type: Array, default: () => [] },
})

const activeTab = ref('report')

watch(() => props.finalReport, (val) => {
  if (val) activeTab.value = 'report'
})

const renderedReport = computed(() => {
  if (!props.finalReport) return ''
  try {
    return marked(props.finalReport)
  } catch {
    return props.finalReport
  }
})

const flatVerificationMap = computed(() => {
  const map = {}
  if (!props.verificationResults || !props.verificationResults.length) return map
  for (const vr of props.verificationResults) {
    if (vr.verification_results && Array.isArray(vr.verification_results)) {
      for (const item of vr.verification_results) {
        if (item.claim_id) {
          map[item.claim_id] = item
        }
      }
    } else if (vr.claim_id) {
      map[vr.claim_id] = vr
    }
  }
  return map
})

const allClaimsWithEvidence = computed(() => {
  const claimSets = props.reviewedClaims.length ? props.reviewedClaims :
                    props.verifiedClaims.length ? props.verifiedClaims :
                    props.extractedClaims

  const flat = []
  for (const compGroup of claimSets) {
    const compName = compGroup.competitor || '未分类'
    const claims = compGroup.claims || []
    for (const claim of claims) {
      const vr = flatVerificationMap.value[claim.claim_id]
      const merged = { ...claim, competitor: compName }
      if (vr) {
        merged.verification_status = vr.status || claim.verification_status
        merged.verification_score = vr.verification_score != null ? vr.verification_score : claim.verification_score
        if (vr.verification_score != null && claim.confidence == null) {
          merged.confidence = vr.verification_score
        }
        if (vr.supporting_evidence && vr.supporting_evidence.length) {
          merged.evidence = [...(claim.evidence || []), ...vr.supporting_evidence]
        }
      } else if (!claim.verification_status) {
        merged.verification_status = 'pending'
      }
      flat.push(merged)
    }
  }
  return flat
})

function getEvidenceSources(claim) {
  return claim.evidence || claim.evidence_sources || []
}

function getConfidenceValue(claim) {
  if (claim.confidence != null) return claim.confidence
  if (claim.verification_score != null) return claim.verification_score
  return 0
}

function verificationClass(status) {
  if (status === 'verified') return 'badge-verified'
  if (status === 'partially_verified' || status === 'auto_passed') return 'badge-partial'
  if (status === 'weak_evidence') return 'badge-weak'
  return 'badge-pending'
}

function verificationLabel(status, score) {
  if (status === 'verified') return '已验证'
  if (status === 'partially_verified') return '部分验证'
  if (status === 'auto_passed') return '自动通过'
  if (status === 'weak_evidence') return '证据不足'
  if (status === 'conflicting') return '存在冲突'
  if (status === 'unverifiable') return '无法验证'
  if (score != null && score >= 0.6) return '部分验证'
  if (score != null && score >= 0.4) return '证据不足'
  return '待验证'
}

function confidenceClass(confidence) {
  if (confidence >= 0.8) return 'fill-high'
  if (confidence >= 0.5) return 'fill-medium'
  return 'fill-low'
}
</script>

<style scoped>
.analysis-card {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 24px;
  box-shadow: var(--shadow);
  max-height: 700px;
  overflow-y: auto;
}

.analysis-card::-webkit-scrollbar {
  width: 4px;
}

.analysis-card::-webkit-scrollbar-track {
  background: transparent;
}

.analysis-card::-webkit-scrollbar-thumb {
  background: var(--border);
  border-radius: 2px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 12px;
  position: sticky;
  top: -24px;
  background: var(--bg);
  padding: 24px 0 20px;
  margin-top: -24px;
  z-index: 1;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.tab-group {
  display: flex;
  gap: 4px;
  background: var(--bg-tertiary);
  padding: 3px;
  border-radius: var(--radius);
}

.tab-btn {
  padding: 6px 16px;
  border: none;
  background: transparent;
  border-radius: var(--radius-sm);
  font-size: 13px;
  font-weight: 500;
  color: var(--text-secondary);
  cursor: pointer;
  transition: var(--transition);
}

.tab-btn.active {
  background: var(--bg);
  color: var(--primary);
  box-shadow: var(--shadow-sm);
}

.markdown-body {
  font-size: 14px;
  line-height: 1.8;
  color: var(--text-primary);
}

.markdown-body :deep(h1) {
  font-size: 22px;
  font-weight: 700;
  color: var(--text-primary);
  border-bottom: 2px solid var(--primary-lighter);
  padding-bottom: 8px;
  margin: 24px 0 16px;
}

.markdown-body :deep(h2) {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 20px 0 12px;
  padding-left: 10px;
  border-left: 3px solid var(--primary);
}

.markdown-body :deep(h3) {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-secondary);
  margin: 16px 0 8px;
}

.markdown-body :deep(p) {
  margin: 8px 0;
}

.markdown-body :deep(ul), .markdown-body :deep(ol) {
  margin: 8px 0;
  padding-left: 20px;
}

.markdown-body :deep(li) {
  margin: 4px 0;
}

.markdown-body :deep(strong) {
  color: var(--text-primary);
  font-weight: 600;
}

.markdown-body :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin: 12px 0;
  font-size: 13px;
  display: block;
  overflow-x: auto;
}

.markdown-body :deep(th), .markdown-body :deep(td) {
  border: 1px solid var(--border);
  padding: 8px 12px;
  text-align: left;
}

.markdown-body :deep(th) {
  background: var(--bg-secondary);
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
}

.markdown-body :deep(tr:hover) {
  background: var(--bg-secondary);
}

.markdown-body :deep(hr) {
  border: none;
  border-top: 1px solid var(--border);
  margin: 16px 0;
}

.markdown-body :deep(blockquote) {
  border-left: 3px solid var(--primary-lighter);
  padding: 8px 16px;
  margin: 12px 0;
  color: var(--text-secondary);
  background: var(--bg-secondary);
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
}

.markdown-body :deep(code) {
  background: var(--bg-tertiary);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 13px;
  font-family: 'SF Mono', 'Cascadia Code', 'Fira Code', 'Consolas', monospace;
}

.markdown-body :deep(pre) {
  background: var(--bg-tertiary);
  padding: 16px;
  border-radius: var(--radius);
  overflow-x: auto;
  margin: 12px 0;
}

.markdown-body :deep(pre code) {
  background: none;
  padding: 0;
}

.empty-state {
  text-align: center;
  padding: 40px 20px;
  color: var(--text-tertiary);
}

.empty-icon {
  font-size: 32px;
  display: block;
  margin-bottom: 8px;
}

.empty-state p {
  font-size: 14px;
}

.claims-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.claim-card {
  padding: 14px;
  border: 1px solid var(--border-light);
  border-radius: var(--radius);
  background: var(--bg-secondary);
}

.claim-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.claim-competitor {
  font-size: 13px;
  font-weight: 600;
  color: var(--primary-dark);
  background: var(--primary-lighter);
  padding: 2px 10px;
  border-radius: 10px;
}

.claim-dimension {
  font-size: 12px;
  font-weight: 500;
  color: #92400e;
  background: var(--warning-light);
  padding: 2px 10px;
  border-radius: 10px;
}

.verification-badge {
  font-size: 11px;
  font-weight: 600;
  padding: 2px 10px;
  border-radius: 10px;
}

.badge-verified {
  background: var(--success-light);
  color: #065f46;
}

.badge-partial {
  background: var(--warning-light);
  color: #92400e;
}

.badge-weak {
  background: var(--error-light);
  color: #991b1b;
}

.badge-pending {
  background: var(--bg-tertiary);
  color: var(--text-tertiary);
}

.claim-statement {
  font-size: 14px;
  color: var(--text-primary);
  line-height: 1.6;
  margin-bottom: 8px;
  word-break: break-word;
}

.confidence-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.confidence-label {
  font-size: 12px;
  color: var(--text-tertiary);
  flex-shrink: 0;
}

.confidence-bar {
  flex: 1;
  height: 6px;
  background: var(--bg-tertiary);
  border-radius: 3px;
  overflow: hidden;
}

.confidence-fill {
  height: 100%;
  border-radius: 3px;
  transition: width 0.5s ease;
}

.fill-high {
  background: var(--success);
}

.fill-medium {
  background: var(--warning);
}

.fill-low {
  background: var(--error);
}

.confidence-value {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  min-width: 36px;
  text-align: right;
}

.claim-evidence {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid var(--border-light);
}

.evidence-label {
  font-size: 12px;
  color: var(--text-tertiary);
  font-weight: 500;
  margin-bottom: 6px;
}

.evidence-source {
  padding: 6px 8px;
  background: var(--bg);
  border-radius: var(--radius-sm);
  margin-bottom: 4px;
}

.evidence-source:last-child {
  margin-bottom: 0;
}

.source-link {
  font-size: 13px;
  color: var(--primary);
  text-decoration: none;
  font-weight: 500;
  transition: var(--transition);
}

.source-link:hover {
  color: var(--primary-dark);
  text-decoration: underline;
}

.source-text {
  font-size: 13px;
  color: var(--text-secondary);
  font-weight: 500;
}

.source-quote {
  display: block;
  font-size: 12px;
  color: var(--text-tertiary);
  font-style: italic;
  margin-top: 2px;
  line-height: 1.5;
  word-break: break-word;
}
</style>
