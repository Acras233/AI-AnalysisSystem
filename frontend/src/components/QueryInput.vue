<template>
  <div class="query-section">
    <div class="query-card">
      <div class="query-label">输入竞品分析需求</div>

      <div class="form-grid">
        <div class="form-group">
          <label class="form-label">产品名称 <span class="required">*</span></label>
          <input
            v-model="form.product_name"
            type="text"
            class="form-input"
            placeholder="例如：Cursor"
            :disabled="isAnalyzing"
          />
        </div>

        <div class="form-group">
          <label class="form-label">目标用户</label>
          <input
            v-model="form.target_users"
            type="text"
            class="form-input"
            placeholder="例如：开发者、程序员"
            :disabled="isAnalyzing"
          />
        </div>

        <div class="form-group full-width">
          <label class="form-label">产品描述</label>
          <textarea
            v-model="form.product_description"
            class="form-textarea"
            placeholder="简要描述你的产品功能和定位..."
            rows="3"
            :disabled="isAnalyzing"
          ></textarea>
        </div>

        <div class="form-group full-width">
          <label class="form-label">核心功能</label>
          <input
            v-model="form.core_features"
            type="text"
            class="form-input"
            placeholder="例如：AI代码补全、多模型支持、上下文理解"
            :disabled="isAnalyzing"
          />
        </div>
      </div>

      <div class="mode-section">
        <label class="form-label">竞品模式</label>
        <div class="mode-toggle">
          <button
            class="mode-btn"
            :class="{ active: form.mode === 'auto' }"
            :disabled="isAnalyzing"
            @click="form.mode = 'auto'"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="11" cy="11" r="8"/>
              <path d="m21 21-4.35-4.35"/>
            </svg>
            自行搜索竞品
          </button>
          <button
            class="mode-btn"
            :class="{ active: form.mode === 'specified' }"
            :disabled="isAnalyzing"
            @click="form.mode = 'specified'"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>
              <circle cx="9" cy="7" r="4"/>
              <line x1="19" y1="8" x2="19" y2="14"/>
              <line x1="22" y1="11" x2="16" y2="11"/>
            </svg>
            指定竞品
          </button>
        </div>

        <transition name="fade">
          <div v-if="form.mode === 'specified'" class="competitors-section">
            <div
              v-for="(comp, idx) in form.competitors"
              :key="idx"
              class="competitor-row"
            >
              <input
                v-model="form.competitors[idx]"
                type="text"
                class="form-input"
                :placeholder="'竞品 ' + (idx + 1)"
                :disabled="isAnalyzing"
              />
              <button
                v-if="form.competitors.length > 1"
                class="btn-remove"
                :disabled="isAnalyzing"
                @click="removeCompetitor(idx)"
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                  <line x1="18" y1="6" x2="6" y2="18"/>
                  <line x1="6" y1="6" x2="18" y2="18"/>
                </svg>
              </button>
            </div>
            <button
              class="btn-add"
              :disabled="isAnalyzing"
              @click="addCompetitor"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                <line x1="12" y1="5" x2="12" y2="19"/>
                <line x1="5" y1="12" x2="19" y2="12"/>
              </svg>
              添加竞品
            </button>
          </div>
        </transition>
      </div>

      <div class="action-row">
        <button
          v-if="!isAnalyzing"
          class="btn-start"
          :disabled="!canSubmit"
          @click="submit"
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
            <polygon points="5 3 19 12 5 21 5 3"/>
          </svg>
          开始分析
        </button>
        <button v-else class="btn-stop" @click="$emit('stop')">
          <span class="stop-icon"></span>
          停止分析
        </button>
      </div>

      <div class="query-examples">
        <span class="examples-label">试试：</span>
        <button class="example-tag" @click="applyExample('Cursor', 'AI代码编辑器，支持智能补全和多模型对话', '开发者', 'AI代码补全、多模型支持、上下文理解')">Cursor 分析</button>
        <button class="example-tag" @click="applyExample('ChatGPT', 'AI对话助手，支持多模态交互', '通用用户', '对话生成、多模态、插件生态')">ChatGPT 分析</button>
        <button class="example-tag" @click="applyExample('Notion', '一体化协作办公平台', '知识工作者、团队', '文档协作、数据库、项目管理')">Notion 分析</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, computed } from 'vue'

const props = defineProps({
  isAnalyzing: Boolean,
})

const emit = defineEmits(['submit', 'stop'])

const form = reactive({
  product_name: '',
  product_description: '',
  target_users: '',
  core_features: '',
  mode: 'auto',
  competitors: [''],
})

const canSubmit = computed(() => {
  if (!form.product_name.trim()) return false
  if (form.mode === 'specified') {
    const validCompetitors = form.competitors.filter(c => c.trim())
    if (validCompetitors.length === 0) return false
  }
  return true
})

function addCompetitor() {
  form.competitors.push('')
}

function removeCompetitor(idx) {
  form.competitors.splice(idx, 1)
}

function submit() {
  if (!canSubmit.value || props.isAnalyzing) return
  const payload = {
    product_name: form.product_name.trim(),
    product_description: form.product_description.trim(),
    target_users: form.target_users.trim(),
    core_features: form.core_features.trim(),
    mode: form.mode,
  }
  if (form.mode === 'specified') {
    payload.competitors = form.competitors.filter(c => c.trim())
  }
  emit('submit', payload)
}

function applyExample(name, desc, users, features) {
  form.product_name = name
  form.product_description = desc
  form.target_users = users
  form.core_features = features
  form.mode = 'auto'
  form.competitors = ['']
}
</script>

<style scoped>
.query-section {
  margin-top: 8px;
}

.query-card {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 24px;
  box-shadow: var(--shadow);
}

.query-label {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 20px;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 20px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.form-group.full-width {
  grid-column: 1 / -1;
}

.form-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-secondary);
}

.required {
  color: var(--error);
}

.form-input {
  padding: 10px 14px;
  border: 1.5px solid var(--border);
  border-radius: var(--radius);
  font-size: 14px;
  color: var(--text-primary);
  background: var(--bg);
  outline: none;
  transition: var(--transition);
  font-family: inherit;
}

.form-input:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px var(--primary-lighter);
}

.form-input::placeholder {
  color: var(--text-tertiary);
}

.form-input:disabled {
  background: var(--bg-tertiary);
  cursor: not-allowed;
}

.form-textarea {
  padding: 10px 14px;
  border: 1.5px solid var(--border);
  border-radius: var(--radius);
  font-size: 14px;
  color: var(--text-primary);
  background: var(--bg);
  outline: none;
  transition: var(--transition);
  resize: vertical;
  min-height: 72px;
  font-family: inherit;
  line-height: 1.5;
}

.form-textarea:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px var(--primary-lighter);
}

.form-textarea::placeholder {
  color: var(--text-tertiary);
}

.form-textarea:disabled {
  background: var(--bg-tertiary);
  cursor: not-allowed;
}

.mode-section {
  margin-bottom: 20px;
}

.mode-section > .form-label {
  margin-bottom: 8px;
  display: block;
}

.mode-toggle {
  display: flex;
  gap: 8px;
}

.mode-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 9px 18px;
  border: 1.5px solid var(--border);
  border-radius: var(--radius);
  background: var(--bg);
  font-size: 13px;
  font-weight: 500;
  color: var(--text-secondary);
  cursor: pointer;
  transition: var(--transition);
}

.mode-btn:hover:not(:disabled) {
  border-color: var(--primary-light);
  color: var(--primary);
}

.mode-btn.active {
  border-color: var(--primary);
  background: var(--primary-lighter);
  color: var(--primary-dark);
}

.mode-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.competitors-section {
  margin-top: 14px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.competitor-row {
  display: flex;
  gap: 8px;
  align-items: center;
}

.competitor-row .form-input {
  flex: 1;
}

.btn-remove {
  width: 34px;
  height: 34px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1.5px solid var(--border);
  border-radius: var(--radius);
  background: var(--bg);
  color: var(--text-tertiary);
  cursor: pointer;
  transition: var(--transition);
  flex-shrink: 0;
}

.btn-remove:hover:not(:disabled) {
  border-color: var(--error);
  color: var(--error);
  background: var(--error-light);
}

.btn-remove:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-add {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border: 1.5px dashed var(--border);
  border-radius: var(--radius);
  background: var(--bg);
  font-size: 13px;
  font-weight: 500;
  color: var(--text-tertiary);
  cursor: pointer;
  transition: var(--transition);
  align-self: flex-start;
}

.btn-add:hover:not(:disabled) {
  border-color: var(--primary);
  color: var(--primary);
  background: var(--primary-lighter);
}

.btn-add:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.action-row {
  display: flex;
  gap: 10px;
  margin-bottom: 16px;
}

.btn-start {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 12px 28px;
  background: var(--primary);
  color: white;
  border: none;
  border-radius: var(--radius);
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: var(--transition);
  white-space: nowrap;
}

.btn-start:hover:not(:disabled) {
  background: var(--primary-dark);
  transform: translateY(-1px);
  box-shadow: var(--shadow-md);
}

.btn-start:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-stop {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 12px 28px;
  background: var(--error);
  color: white;
  border: none;
  border-radius: var(--radius);
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: var(--transition);
  white-space: nowrap;
}

.btn-stop:hover {
  background: #dc2626;
}

.stop-icon {
  width: 12px;
  height: 12px;
  background: white;
  border-radius: 2px;
}

.query-examples {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.examples-label {
  font-size: 13px;
  color: var(--text-tertiary);
}

.example-tag {
  padding: 5px 14px;
  border: 1px solid var(--border);
  border-radius: 20px;
  background: var(--bg);
  font-size: 13px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: var(--transition);
}

.example-tag:hover {
  border-color: var(--primary);
  color: var(--primary);
  background: var(--primary-lighter);
}
</style>
