<template>
  <div class="strategy-view">
    <div class="header">
      <h2>策略管理</h2>
      <el-button type="primary" @click="showCreateDialog = true">新建策略</el-button>
    </div>

    <el-row :gutter="16" style="margin-top: 20px">
      <el-col :span="8" v-for="strategy in strategies" :key="strategy.id">
        <el-card class="strategy-card" @click="$router.push(`/strategies/${strategy.id}`)">
          <template #header>
            <div class="card-header">
              <span>{{ strategy.name }}</span>
              <el-button size="small" type="danger" @click.stop="handleDelete(strategy.id)">删除</el-button>
            </div>
          </template>
          <p>{{ strategy.description || '暂无描述' }}</p>
          <p class="time">创建于 {{ strategy.created_at }}</p>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="showCreateDialog" title="新建策略" width="600px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="名称">
          <el-input v-model="form.name" placeholder="策略名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" rows="2" />
        </el-form-item>
        <el-form-item label="模板">
          <el-select v-model="selectedTemplate" placeholder="选择模板" @change="loadTemplate">
            <el-option v-for="t in templates" :key="t.key" :label="t.name" :value="t.key" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="handleCreate">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useStrategyStore } from '../stores/strategy'
import { getTemplates, getTemplate } from '../api/strategies'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

const router = useRouter()
const store = useStrategyStore()
const strategies = computed(() => store.strategies)

const showCreateDialog = ref(false)
const templates = ref<any[]>([])
const selectedTemplate = ref('')
const form = ref({ name: '', description: '', code: '' })

async function loadTemplate(key: string) {
  const res = await getTemplate(key)
  form.value.code = res.data.code
  if (!form.value.name) form.value.name = res.data.name
  if (!form.value.description) form.value.description = res.data.description
}

async function handleCreate() {
  if (!form.value.name) {
    ElMessage.warning('请输入策略名称')
    return
  }
  const result = await store.addStrategy(form.value)
  showCreateDialog.value = false
  router.push(`/strategies/${result.strategy.id}`)
}

async function handleDelete(id: string) {
  await store.removeStrategy(id)
  ElMessage.success('已删除')
}

onMounted(async () => {
  store.fetchStrategies()
  const res = await getTemplates()
  templates.value = res.data.templates
})
</script>

<style scoped>
.header { display: flex; justify-content: space-between; align-items: center; }
.strategy-card { cursor: pointer; margin-bottom: 16px; }
.strategy-card:hover { box-shadow: 0 4px 12px rgba(0,0,0,0.1); }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.time { color: #999; font-size: 12px; margin-top: 8px; }
</style>
