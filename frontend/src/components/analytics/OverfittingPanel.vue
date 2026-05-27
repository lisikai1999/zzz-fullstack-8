<template>
  <div v-if="wfResult">
    <el-row :gutter="16">
      <el-col :span="8">
        <el-statistic title="IS Sharpe均值" :value="wfResult.avg_is_sharpe" :precision="2" />
      </el-col>
      <el-col :span="8">
        <el-statistic title="OOS Sharpe均值" :value="wfResult.avg_oos_sharpe" :precision="2" />
      </el-col>
      <el-col :span="8">
        <el-statistic title="衰减比">
          <template #default>
            <span :class="{ overfit: wfResult.is_overfit }">
              {{ wfResult.degradation_ratio?.toFixed(2) }}
            </span>
          </template>
        </el-statistic>
      </el-col>
    </el-row>

    <el-alert
      v-if="wfResult.is_overfit"
      type="error"
      title="过拟合警告：OOS表现显著低于IS，策略可能存在过拟合"
      style="margin-top: 12px"
      show-icon
    />

    <div v-if="wfResult.deflated_sharpe !== null" style="margin-top: 12px">
      <el-descriptions border>
        <el-descriptions-item label="Deflated Sharpe">{{ wfResult.deflated_sharpe?.toFixed(4) }}</el-descriptions-item>
      </el-descriptions>
    </div>

    <WalkForwardChart v-if="wfResult.segments" :segments="wfResult.segments" style="margin-top: 16px" />
  </div>
</template>

<script setup lang="ts">
import WalkForwardChart from '../charts/WalkForwardChart.vue'

defineProps<{
  wfResult: any
}>()
</script>

<style scoped>
.overfit { color: #f56c6c; font-weight: bold; }
</style>
