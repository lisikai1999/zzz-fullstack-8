<template>
  <div class="data-view">
    <h2>数据管理</h2>

    <el-card style="margin-top: 16px">
      <template #header>拉取数据</template>
      <el-form :model="fetchForm" inline>
        <el-form-item label="标的">
          <el-input v-model="fetchForm.symbol" placeholder="000001.SZ" style="width: 150px" />
        </el-form-item>
        <el-form-item label="开始">
          <el-date-picker v-model="fetchForm.start_date" type="date" />
        </el-form-item>
        <el-form-item label="结束">
          <el-date-picker v-model="fetchForm.end_date" type="date" />
        </el-form-item>
        <el-form-item label="频率">
          <el-select v-model="fetchForm.freq" style="width: 100px">
            <el-option label="日线" value="daily" />
            <el-option label="分钟线" value="minute" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleFetch">拉取</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card style="margin-top: 16px">
      <template #header>已有标的</template>
      <el-table :data="symbols" stripe>
        <el-table-column prop="symbol" label="代码" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import client from '../api/client'

const fetchForm = ref({
  symbol: '',
  start_date: '',
  end_date: '',
  freq: 'daily',
})

const symbols = ref<any[]>([])

async function handleFetch() {
  if (!fetchForm.value.symbol) {
    ElMessage.warning('请输入标的代码')
    return
  }
  await client.post('/data/fetch', fetchForm.value)
  ElMessage.success('数据拉取任务已提交')
}

async function loadSymbols() {
  try {
    const res = await client.get('/data/symbols')
    symbols.value = (res.data.symbols || []).map((s: string) => ({ symbol: s }))
  } catch {
    symbols.value = []
  }
}

onMounted(loadSymbols)
</script>
