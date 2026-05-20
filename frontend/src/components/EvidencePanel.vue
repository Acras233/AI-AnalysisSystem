<template>
  <div class="evidence-card">
    <div class="card-header">
      <h3 class="card-title">🛡️ 证据与声明</h3>
      <span v-if="totalClaims" class="claim-count">{{ totalClaims }} 条声明</span>
    </div>

    <div v-if="!groupedClaims || !Object.keys(groupedClaims).length" class="empty-state">
      <span class="empty-icon">🛡️</span>
      <p>等待证据提取...</p>
    </div>

    <div v-else class="competitor-groups">
      <div
        v-for="(claims, competitor) in groupedClaims"
        :key="competitor"
        class="competitor-group"
      >
        <div class="competitor-header">
          <span class="competitor-name">{{ competitor }}</span>
          <span class="competitor-claim-count">{{ claims.length }} 条</span>
        </div>

        <div class="claims-list">
          <div
            v-for="(claim, cIdx) in claims"
            :key="cIdx"
            class="claim-item"
          >
            <div class="claim-main">
              <div class="claim-statement">{{ claim.statement || claim.claim || claim.content }}</div>
              <div class="claim-meta">
                <span v-if="claim.dimension" class="claim-dimension">{{ claim.dimension }}</span>
                <span
                  class="verification-badge"
                  :class="verificationClass(claim.verification_status || claim.verification_score >= 0.6 ? 'partially_verified' : 'weak_evidence')"
                >
                  {{ verificationLabel(claim.verification_status, claim.verification_score) }}
                </span>
              </div>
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
            </div>

            <button
              v-if="getEvidenceSources(claim).length"
              class="btn-view-sources"
              @click="toggleSources(competitor + '-' + cIdx)"
            >
              {{ expandedSources[competitor + '-' + cIdx] ? '收起来源' : '查看来源' }}
              <span class="source-count">({{ getEvidenceSources(claim).length }})</span>
            </button>

            <transition name="fade">
              <div
                v-if="expandedSources[competitor + '-' + cIdx]"
                class="evidence-sources"
              >
                <div
                  v-for="(source, sIdx) in getEvidenceSources(claim)"
                  :key="sIdx"
                  class="source-item"
                >
                  <div class="source-header">
                    <span class="source-title">{{ source.source_title || source.title || '来源' }}</span>
                    <a
                      v-if="source.source_url || source.url"
                      :href="source.source_url || source.url"
                      target="_blank"
                      rel="noopener"
                      class="source-link"
                    >链接 ↗</a>
                  </div>
                  <div v-if="source.quote || source.snippet" class="source-quote">
                    "{{ source.quote || source.snippet }}"
                  </div>
                </div>
              </div>
            </transition>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, computed } from 'vue'

const props = defineProps({
  claims: { type: Array, default: () => [] },
  verificationResults: { type: Array, default: () => [] },
})

const expandedSources = reactive({})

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

const groupedClaims = computed(() => {
  const allClaims = flattenClaims()
  const groups = {}
  allClaims.forEach(claim => {
    const comp = claim.competitor || claim.competitor_name || '未分类'
    if (!groups[comp]) groups[comp] = []
    groups[comp].push(claim)
  })
  return groups
})

const totalClaims = computed(() => {
  return Object.values(groupedClaims.value).reduce((sum, claims) => sum + claims.length, 0)
})

function flattenClaims() {
  if (!props.claims.length) return []
  const flat = []
  for (const compGroup of props.claims) {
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
      } else if (claim.verification_status) {
        // already has status from filter_verified_claims
      } else {
        merged.verification_status = 'pending'
      }
      flat.push(merged)
    }
  }
  return flat
}

function getEvidenceSources(claim) {
  return claim.evidence || claim.evidence_sources || []
}

function getConfidenceValue(claim) {
  if (claim.confidence != null) return claim.confidence
  if (claim.verification_score != null) return claim.verification_score
  return 0
}

function toggleSources(key) {
  expandedSources[key] = !expandedSources[key]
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
.evidence-card {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 24px;
  box-shadow: var(--shadow);
  max-height: 600px;
  overflow-y: auto;
}

.evidence-card::-webkit-scrollbar {
  width: 4px;
}

.evidence-card::-webkit-scrollbar-track {
  background: transparent;
}

.evidence-card::-webkit-scrollbar-thumb {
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

.claim-count {
  font-size: 13px;
  color: var(--text-tertiary);
  background: var(--bg-tertiary);
  padding: 3px 10px;
  border-radius: 12px;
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

.competitor-groups {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.competitor-group {
  border: 1px solid var(--border-light);
  border-radius: var(--radius);
  overflow: hidden;
}

.competitor-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  background: var(--bg-secondary);
}

.competitor-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.competitor-claim-count {
  font-size: 12px;
  color: var(--text-tertiary);
}

.claims-list {
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.claim-item {
  padding: 12px;
  border: 1px solid var(--border-light);
  border-radius: var(--radius);
  background: var(--bg);
}

.claim-main {
  margin-bottom: 8px;
}

.claim-statement {
  font-size: 14px;
  color: var(--text-primary);
  line-height: 1.6;
  margin-bottom: 8px;
  word-break: break-word;
}

.claim-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.claim-dimension {
  font-size: 12px;
  font-weight: 500;
  color: var(--primary-dark);
  background: var(--primary-lighter);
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

.confidence-row {
  display: flex;
  align-items: center;
  gap: 8px;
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

.btn-view-sources {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--bg);
  font-size: 12px;
  font-weight: 500;
  color: var(--primary);
  cursor: pointer;
  transition: var(--transition);
}

.btn-view-sources:hover {
  background: var(--primary-lighter);
  border-color: var(--primary);
}

.source-count {
  color: var(--text-tertiary);
}

.evidence-sources {
  margin-top: 10px;
  padding: 10px;
  background: var(--bg-secondary);
  border-radius: var(--radius-sm);
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.source-item {
  padding: 8px 10px;
  background: var(--bg);
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-light);
}

.source-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 4px;
}

.source-title {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.source-link {
  font-size: 12px;
  color: var(--primary);
  text-decoration: none;
  flex-shrink: 0;
  transition: var(--transition);
}

.source-link:hover {
  color: var(--primary-dark);
  text-decoration: underline;
}

.source-quote {
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.5;
  font-style: italic;
  border-left: 3px solid var(--primary-lighter);
  padding-left: 8px;
  word-break: break-word;
}
</style>
