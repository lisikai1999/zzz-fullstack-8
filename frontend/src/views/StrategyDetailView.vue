<template>
  <div class="strategy-detail" v-if="strategy">
    <div class="header">
      <h2>{{ strategy.name }}</h2>
      <div>
        <el-button @click="saveVersion">保存版本</el-button>
        <el-button type="primary" @click="showBacktestDialog = true">运行回测</el-button>
        <el-button type="warning" @click="showWFDialog = true">Walk-Forward</el-button>
      </div>
    </div>

    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="18">
        <el-card>
          <template #header>策略代码</template>
          <div ref="editorContainer" style="height: 500px; border: 1px solid #ddd;"></div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <template #header>版本历史</template>
          <el-timeline>
            <el-timeline-item
              v-for="v in versions"
              :key="v.id"
              :timestamp="v.created_at"
              @click="loadVersion(v)"
            >
              v{{ v.version_number }}: {{ v.commit_message || '无说明' }}
            </el-timeline-item>
          </el-timeline>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="showBacktestDialog" title="回测配置" width="500px">
      <el-form :model="btConfig" label-width="100px">
        <el-form-item label="标的代码">
          <el-input v-model="btConfig.symbol" placeholder="000001.SZ" />
        </el-form-item>
        <el-form-item label="开始日期">
          <el-date-picker v-model="btConfig.start_date" type="date" />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker v-model="btConfig.end_date" type="date" />
        </el-form-item>
        <el-form-item label="初始资金">
          <el-input-number v-model="btConfig.initial_capital" :min="10000" :step="100000" />
        </el-form-item>
        <el-form-item label="手续费率">
          <el-input-number v-model="btConfig.commission_rate" :min="0" :max="0.01" :step="0.0001" :precision="4" />
        </el-form-item>
        <el-form-item label="滑点(bps)">
          <el-input-number v-model="btConfig.slippage_bps" :min="0" :max="50" :step="0.5" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showBacktestDialog = false">取消</el-button>
        <el-button type="primary" @click="runBacktest">提交回测</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showWFDialog" title="Walk-Forward 配置" width="500px">
      <el-form :model="wfConfig" label-width="120px">
        <el-form-item label="标的代码">
          <el-input v-model="wfConfig.symbol" placeholder="000001.SZ" />
        </el-form-item>
        <el-form-item label="开始日期">
          <el-date-picker v-model="wfConfig.start_date" type="date" />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker v-model="wfConfig.end_date" type="date" />
        </el-form-item>
        <el-form-item label="IS窗口(天)">
          <el-input-number v-model="wfConfig.is_window_days" :min="60" :max="1000" />
        </el-form-item>
        <el-form-item label="OOS窗口(天)">
          <el-input-number v-model="wfConfig.oos_window_days" :min="20" :max="500" />
        </el-form-item>
        <el-form-item label="步进(天)">
          <el-input-number v-model="wfConfig.step_days" :min="20" :max="500" />
        </el-form-item>
        <el-form-item label="锚定模式">
          <el-switch v-model="wfConfig.anchored" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showWFDialog = false">取消</el-button>
        <el-button type="primary" @click="runWalkForward">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getStrategy, listVersions, createVersion } from '../api/strategies'
import { submitBacktest, submitWalkForward } from '../api/backtests'
import * as monaco from 'monaco-editor'

const route = useRoute()
const router = useRouter()
const strategyId = route.params.id as string

const strategy = ref<any>(null)
const versions = ref<any[]>([])
const editorContainer = ref<HTMLElement>()
let editor: monaco.editor.IStandaloneCodeEditor | null = null

const showBacktestDialog = ref(false)
const showWFDialog = ref(false)

const btConfig = ref({
  symbol: '000001.SZ',
  start_date: '2022-01-01',
  end_date: '2023-12-31',
  initial_capital: 1000000,
  commission_rate: 0.0003,
  slippage_bps: 1.0,
})

const wfConfig = ref({
  symbol: '000001.SZ',
  start_date: '2020-01-01',
  end_date: '2023-12-31',
  is_window_days: 252,
  oos_window_days: 63,
  step_days: 63,
  anchored: false,
})

async function loadData() {
  const res = await getStrategy(strategyId)
  strategy.value = res.data
  const vRes = await listVersions(strategyId)
  versions.value = vRes.data.versions
}

function loadVersion(v: any) {
  if (editor) {
    editor.setValue(v.code)
  }
}

async function saveVersion() {
  if (!editor) return
  const code = editor.getValue()
  const msg = prompt('版本说明:') || ''
  await createVersion(strategyId, { code, commit_message: msg })
  ElMessage.success('版本已保存')
  await loadData()
}

async function runBacktest() {
  if (!strategy.value?.current_version_id) return
  const res = await submitBacktest({
    strategy_version_id: strategy.value.current_version_id,
    symbol: btConfig.value.symbol,
    start_date: btConfig.value.start_date,
    end_date: btConfig.value.end_date,
    initial_capital: btConfig.value.initial_capital,
    commission_rate: btConfig.value.commission_rate,
    slippage_bps: btConfig.value.slippage_bps,
  })
  showBacktestDialog.value = false
  ElMessage.success('回测已提交')
  router.push(`/backtest/${res.data.run_id}`)
}

async function runWalkForward() {
  if (!strategy.value?.current_version_id) return
  const res = await submitWalkForward({
    strategy_version_id: strategy.value.current_version_id,
    ...wfConfig.value,
  })
  showWFDialog.value = false
  ElMessage.success('Walk-Forward 已提交')
  router.push(`/walk-forward/${res.data.wf_id}`)
}

onMounted(async () => {
  await loadData()
  if (editorContainer.value) {
    const latestCode = versions.value.length > 0 ? versions.value[0].code : ''
    editor = monaco.editor.create(editorContainer.value, {
      value: latestCode,
      language: 'python',
      theme: 'vs-dark',
      minimap: { enabled: false },
      fontSize: 14,
      automaticLayout: true,
    })
  }
})

onBeforeUnmount(() => {
  editor?.dispose()
})
</script>

<style scoped>
.header { display: flex; justify-content: space-between; align-items: center; }
</style>
