import { reactive } from 'vue'
import { analyzeCompetitors } from '../services/api'

const STEPS = [
  { key: 'competitor_finder', name: 'Competitor Finder', icon: '🔎', desc: '竞品发现' },
  { key: 'planner', name: 'Planner Agent', icon: '📋', desc: '任务规划' },
  { key: 'search', name: 'Search Agent', icon: '🔍', desc: '信息搜索' },
  { key: 'analysis', name: 'Analysis Agent', icon: '📊', desc: '竞品分析' },
  { key: 'verifier', name: 'Verifier Agent', icon: '🛡️', desc: '结果验证' },
  { key: 'review', name: 'Review Agent', icon: '✅', desc: '结果审核' },
  { key: 'report', name: 'Report Agent', icon: '📝', desc: '报告生成' },
]

const state = reactive({
  isAnalyzing: false,
  currentStep: '',
  stepStatuses: {},
  competitors: [],
  discoveredCompetitors: [],
  dimensions: [],
  tasks: [],
  searchResults: {},
  extractedClaims: [],
  verificationResults: [],
  verifiedClaims: [],
  reviewedClaims: [],
  finalReport: '',
  reportId: '',
  error: '',
  completed: false,
  executionLogs: [],
  traceMap: {},
})

let abortFn = null

export function useAnalysis() {
  function reset() {
    state.isAnalyzing = false
    state.currentStep = ''
    state.stepStatuses = {}
    state.competitors = []
    state.discoveredCompetitors = []
    state.dimensions = []
    state.tasks = []
    state.searchResults = {}
    state.extractedClaims = []
    state.verificationResults = []
    state.verifiedClaims = []
    state.reviewedClaims = []
    state.finalReport = ''
    state.reportId = ''
    state.error = ''
    state.completed = false
    state.executionLogs = []
    state.traceMap = {}
  }

  function startAnalysis(payload) {
    reset()
    state.isAnalyzing = true
    STEPS.forEach((s) => { state.stepStatuses[s.key] = 'pending' })
    abortFn = analyzeCompetitors(payload, handleEvent)
  }

  function stopAnalysis() {
    if (abortFn) { abortFn(); abortFn = null }
    state.isAnalyzing = false
  }

  function addLogs(newLogs) {
    if (!newLogs || !newLogs.length) return
    const existingKeys = new Set(
      state.executionLogs.map(l => `${l.agent}-${l.action}-${l.detail}`)
    )
    for (const log of newLogs) {
      const key = `${log.agent}-${log.action}-${log.detail}`
      if (!existingKeys.has(key)) {
        state.executionLogs.push(log)
        existingKeys.add(key)
      }
    }
  }

  function flattenVerificationResults(vr) {
    if (!vr) return []
    if (Array.isArray(vr)) {
      const flat = []
      for (const item of vr) {
        if (item.verification_results && Array.isArray(item.verification_results)) {
          flat.push(...item.verification_results)
        } else if (item.claim_id) {
          flat.push(item)
        } else {
          flat.push(item)
        }
      }
      return flat
    }
    return [vr]
  }

  function handleEvent(event) {
    switch (event.type) {
      case 'step':
        state.currentStep = event.step
        state.stepStatuses[event.step] = 'running'
        processDetail(event.step, event.detail)
        setTimeout(() => {
          if (state.stepStatuses[event.step] === 'running') {
            state.stepStatuses[event.step] = 'done'
          }
        }, 500)
        break
      case 'complete':
        state.isAnalyzing = false
        state.completed = true
        state.reportId = event.report_id
        state.competitors = event.competitors || []
        if (event.trace_map) state.traceMap = event.trace_map
        if (event.execution_logs) addLogs(event.execution_logs)
        if (event.claims) state.extractedClaims = event.claims
        if (event.verification_results) {
          state.verificationResults = flattenVerificationResults(event.verification_results)
        }
        STEPS.forEach((s) => { state.stepStatuses[s.key] = 'done' })
        break
      case 'error':
        state.isAnalyzing = false
        state.error = event.message
        break
    }
  }

  function processDetail(step, detail) {
    if (!detail) return
    if (step === 'competitor_finder') {
      if (detail.discovered_competitors) state.discoveredCompetitors = detail.discovered_competitors
      if (detail.competitors) state.competitors = detail.competitors
    } else if (step === 'planner') {
      if (detail.competitors) state.competitors = detail.competitors
      if (detail.dimensions) state.dimensions = detail.dimensions
      if (detail.tasks) state.tasks = detail.tasks
    } else if (step === 'search') {
      if (detail.results) state.searchResults = detail.results
    } else if (step === 'analysis') {
      if (detail.extracted_claims) state.extractedClaims = detail.extracted_claims
    } else if (step === 'verifier') {
      if (detail.verification_results) {
        state.verificationResults = flattenVerificationResults(detail.verification_results)
      }
      if (detail.verified_claims) state.verifiedClaims = detail.verified_claims
    } else if (step === 'review') {
      if (detail.reviewed_claims) state.reviewedClaims = detail.reviewed_claims
    } else if (step === 'report') {
      if (detail.final_report) state.finalReport = detail.final_report
    }
    if (detail.execution_logs) {
      addLogs(detail.execution_logs)
    }
    if (detail.trace_map) {
      state.traceMap = { ...state.traceMap, ...detail.trace_map }
    }
  }

  return { state, STEPS, startAnalysis, stopAnalysis, reset }
}
