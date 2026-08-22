<script setup lang="ts">
import { onMounted, watch } from "vue"
import { useWorkspaceStore } from "@/stores/workspace"
import { useAuditStore } from "@/stores/audit"
import Card from "@/components/common/Card.vue"
import Badge from "@/components/common/Badge.vue"
import LoadingSpinner from "@/components/common/LoadingSpinner.vue"
import EmptyState from "@/components/common/EmptyState.vue"

const workspaceStore = useWorkspaceStore()
const auditStore = useAuditStore()

const loadLogs = async () => {
  if (workspaceStore.currentWorkspace) {
    await auditStore.fetchLogs(workspaceStore.currentWorkspace.id)
  }
}

watch(
  () => workspaceStore.currentWorkspace?.id,
  () => {
    loadLogs()
  }
)

onMounted(() => {
  loadLogs()
})

const formatTime = (ts: string) => {
  try {
    const d = new Date(ts)
    return d.toLocaleString("ru-RU", {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    })
  } catch {
    return ts
  }
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between flex-wrap gap-4">
      <div>
        <h1 class="text-xl font-bold text-slate-900 tracking-tight">Журнал аудита (Audit Log)</h1>
        <p class="text-xs text-slate-500 mt-0.5">
          Неизменяемый журнал всех административных и пользовательских действий в рабочем пространстве
        </p>
      </div>

      <button
        type="button"
        class="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-200 bg-white text-xs font-medium text-slate-700 hover:bg-slate-50 shadow-sm cursor-pointer"
        @click="loadLogs"
      >
        <svg class="w-3.5 h-3.5 text-slate-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
        </svg>
        <span>Обновить</span>
      </button>
    </div>

    <!-- Loading State -->
    <LoadingSpinner v-if="auditStore.isLoading" text="Загрузка журнала аудита..." />

    <!-- Table Card -->
    <Card v-else-if="auditStore.logs.length > 0" :no-padding="true">
      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs">
          <thead>
            <tr class="bg-slate-50/80 border-b border-slate-200 text-slate-500 font-semibold uppercase tracking-wider">
              <th class="py-3 px-4">Время</th>
              <th class="py-3 px-4">Пользователь</th>
              <th class="py-3 px-4">Действие</th>
              <th class="py-3 px-4">Сущность</th>
              <th class="py-3 px-4">IP Адрес</th>
              <th class="py-3 px-4">Метаданные</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr v-for="log in auditStore.logs" :key="log.id" class="hover:bg-slate-50 transition-colors">
              <td class="py-3 px-4 text-slate-500 font-mono">
                {{ formatTime(log.created_at) }}
              </td>
              <td class="py-3 px-4">
                <div class="font-medium text-slate-900 font-mono">
                  {{ log.user_email || 'Система' }}
                </div>
              </td>
              <td class="py-3 px-4">
                <Badge status="info">
                  {{ log.action }}
                </Badge>
              </td>
              <td class="py-3 px-4 text-slate-700">
                <span class="font-semibold">{{ log.entity_type }}</span>
                <span v-if="log.entity_id" class="text-[10px] text-slate-400 font-mono block truncate max-w-[100px]">
                  {{ log.entity_id }}
                </span>
              </td>
              <td class="py-3 px-4 font-mono text-slate-500">
                {{ log.ip_address || '—' }}
              </td>
              <td class="py-3 px-4 text-slate-500 font-mono text-[11px] max-w-xs truncate" :title="JSON.stringify(log.metadata_json)">
                {{ log.metadata_json ? JSON.stringify(log.metadata_json) : '—' }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </Card>

    <EmptyState
      v-else
      title="Записи аудита отсутствуют"
      description="Здесь будут фиксироваться все изменения настроек и действия пользователей."
    />
  </div>
</template>
