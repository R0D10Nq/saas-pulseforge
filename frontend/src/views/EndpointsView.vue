<script setup lang="ts">
import { onMounted, watch } from "vue"
import { useWorkspaceStore } from "@/stores/workspace"
import { useEndpointStore } from "@/stores/endpoint"
import Card from "@/components/common/Card.vue"
import Badge from "@/components/common/Badge.vue"
import LoadingSpinner from "@/components/common/LoadingSpinner.vue"
import EmptyState from "@/components/common/EmptyState.vue"

const workspaceStore = useWorkspaceStore()
const endpointStore = useEndpointStore()

const loadEndpoints = async () => {
  if (workspaceStore.currentWorkspace) {
    await endpointStore.fetchAllWorkspaceEndpoints(workspaceStore.currentWorkspace.id)
  }
}

watch(
  () => workspaceStore.currentWorkspace?.id,
  () => {
    loadEndpoints()
  }
)

onMounted(() => {
  loadEndpoints()
})
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between flex-wrap gap-4">
      <div>
        <h1 class="text-xl font-bold text-slate-900 tracking-tight">Вебхук-эндпоинты</h1>
        <p class="text-xs text-slate-500 mt-0.5">
          Все зарегистрированные точки приема и доставки вебхуков в текущем пространстве
        </p>
      </div>
    </div>

    <!-- Loading State -->
    <LoadingSpinner v-if="endpointStore.isLoading" text="Загрузка эндпоинтов..." />

    <!-- Endpoints Table Card -->
    <Card v-else-if="endpointStore.endpoints.length > 0" :no-padding="true">
      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs">
          <thead>
            <tr class="bg-slate-50/80 border-b border-slate-200 text-slate-500 font-semibold uppercase tracking-wider">
              <th class="py-3 px-4">Эндпоинт</th>
              <th class="py-3 px-4">Проект</th>
              <th class="py-3 px-4">Публичный ключ</th>
              <th class="py-3 px-4">Целевой URL</th>
              <th class="py-3 px-4">Статус</th>
              <th class="py-3 px-4">Событий</th>
              <th class="py-3 px-4 text-right">Действия</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr
              v-for="ep in endpointStore.endpoints"
              :key="ep.id"
              class="hover:bg-slate-50 transition-colors"
            >
              <td class="py-3 px-4">
                <span class="font-bold text-slate-900">{{ ep.name }}</span>
              </td>
              <td class="py-3 px-4 text-slate-600 font-medium">
                {{ ep.project_name || '—' }}
              </td>
              <td class="py-3 px-4 font-mono text-slate-600">
                <span class="bg-slate-100 px-2 py-0.5 rounded border border-slate-200">
                  {{ ep.public_key }}
                </span>
              </td>
              <td class="py-3 px-4 font-mono text-slate-500 max-w-xs truncate" :title="ep.target_url">
                {{ ep.target_url }}
              </td>
              <td class="py-3 px-4">
                <Badge :status="ep.is_active ? 'ACTIVE' : 'DISABLED'">
                  {{ ep.is_active ? 'Активен' : 'Отключен' }}
                </Badge>
              </td>
              <td class="py-3 px-4 text-slate-700 font-medium">
                {{ ep.events_count || 0 }}
              </td>
              <td class="py-3 px-4 text-right">
                <RouterLink
                  :to="`/endpoints/${ep.id}`"
                  class="text-blue-600 hover:text-blue-800 font-semibold hover:underline"
                >
                  Настроить →
                </RouterLink>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </Card>

    <EmptyState
      v-else
      title="Эндпоинты не найдены"
      description="Перейдите в раздел «Проекты» и создайте эндпоинт внутри проекта."
    />
  </div>
</template>
