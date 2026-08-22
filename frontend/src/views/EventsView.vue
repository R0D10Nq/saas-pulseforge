<script setup lang="ts">
import { ref, onMounted, watch } from "vue"
import { useRouter } from "vue-router"
import { useWorkspaceStore } from "@/stores/workspace"
import { useEndpointStore } from "@/stores/endpoint"
import { useEventStore } from "@/stores/event"
import Card from "@/components/common/Card.vue"
import Badge from "@/components/common/Badge.vue"
import Pagination from "@/components/common/Pagination.vue"
import LoadingSpinner from "@/components/common/LoadingSpinner.vue"
import EmptyState from "@/components/common/EmptyState.vue"

const router = useRouter()
const workspaceStore = useWorkspaceStore()
const endpointStore = useEndpointStore()
const eventStore = useEventStore()

const search = ref("")
const selectedStatus = ref("")
const selectedEndpointId = ref("")
const currentPage = ref(1)
const pageSize = ref(25)

const loadEvents = async () => {
  if (workspaceStore.currentWorkspace) {
    await eventStore.fetchEvents(workspaceStore.currentWorkspace.id, {
      page: currentPage.value,
      page_size: pageSize.value,
      status: selectedStatus.value || undefined,
      endpoint_id: selectedEndpointId.value || undefined,
      search: search.value || undefined,
    })
  }
}

const handlePageChange = (newPage: number) => {
  currentPage.value = newPage
  loadEvents()
}

const handleFilterChange = () => {
  currentPage.value = 1
  loadEvents()
}

watch(
  () => workspaceStore.currentWorkspace?.id,
  async () => {
    if (workspaceStore.currentWorkspace) {
      await endpointStore.fetchAllWorkspaceEndpoints(workspaceStore.currentWorkspace.id)
      await loadEvents()
    }
  }
)

onMounted(async () => {
  if (workspaceStore.currentWorkspace) {
    await endpointStore.fetchAllWorkspaceEndpoints(workspaceStore.currentWorkspace.id)
    await loadEvents()
  }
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
        <h1 class="text-xl font-bold text-slate-900 tracking-tight">Журнал событий</h1>
        <p class="text-xs text-slate-500 mt-0.5">
          Все входящие вебхуки и история их обработки
        </p>
      </div>

      <button
        type="button"
        class="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-200 bg-white text-xs font-medium text-slate-700 hover:bg-slate-50 shadow-sm cursor-pointer"
        @click="loadEvents"
      >
        <svg class="w-3.5 h-3.5 text-slate-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
        </svg>
        <span>Обновить</span>
      </button>
    </div>

    <!-- Filters Bar -->
    <div class="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between flex-wrap gap-3">
      <div class="flex items-center gap-3 flex-wrap flex-1">
        <!-- Search Input -->
        <div class="relative min-w-[200px] flex-1">
          <input
            v-model="search"
            type="text"
            placeholder="Поиск по типу события, ID..."
            class="w-full pl-9 pr-3.5 py-1.5 rounded-lg border border-slate-300 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
            @keyup.enter="handleFilterChange"
          />
          <svg class="w-4 h-4 text-slate-400 absolute left-3 top-2 pointer-events-none" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </div>

        <!-- Status Filter -->
        <select
          v-model="selectedStatus"
          class="bg-white border border-slate-300 text-xs rounded-lg px-3 py-1.5 text-slate-700 focus:outline-none focus:ring-1 focus:ring-blue-500 cursor-pointer"
          @change="handleFilterChange"
        >
          <option value="">Все статусы</option>
          <option value="DELIVERED">Доставлено (DELIVERED)</option>
          <option value="PROCESSING">В обработке (PROCESSING)</option>
          <option value="FAILED">Ошибка (FAILED)</option>
          <option value="RECEIVED">Получено (RECEIVED)</option>
        </select>

        <!-- Endpoint Filter -->
        <select
          v-model="selectedEndpointId"
          class="bg-white border border-slate-300 text-xs rounded-lg px-3 py-1.5 text-slate-700 focus:outline-none focus:ring-1 focus:ring-blue-500 cursor-pointer"
          @change="handleFilterChange"
        >
          <option value="">Все эндпоинты</option>
          <option
            v-for="ep in endpointStore.endpoints"
            :key="ep.id"
            :value="ep.id"
          >
            {{ ep.name }}
          </option>
        </select>
      </div>

      <button
        type="button"
        class="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold rounded-lg shadow-sm"
        @click="handleFilterChange"
      >
        Применить
      </button>
    </div>

    <!-- Events Table Card -->
    <Card :no-padding="true">
      <LoadingSpinner v-if="eventStore.isLoading" text="Загрузка событий..." />

      <div v-else-if="eventStore.events.length > 0" class="overflow-x-auto">
        <table class="w-full text-left text-xs">
          <thead>
            <tr class="bg-slate-50/80 border-b border-slate-200 text-slate-500 font-semibold uppercase tracking-wider">
              <th class="py-3 px-4">Время</th>
              <th class="py-3 px-4">Тип события</th>
              <th class="py-3 px-4">Эндпоинт</th>
              <th class="py-3 px-4">Статус</th>
              <th class="py-3 px-4">Попытки</th>
              <th class="py-3 px-4">Задержка</th>
              <th class="py-3 px-4 text-right">Детали</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr
              v-for="ev in eventStore.events"
              :key="ev.id"
              class="hover:bg-slate-50 transition-colors cursor-pointer"
              @click="router.push(`/events/${ev.id}`)"
            >
              <td class="py-3 px-4 text-slate-500 font-mono">
                {{ formatTime(ev.received_at) }}
              </td>
              <td class="py-3 px-4">
                <span class="font-mono font-medium text-slate-900 bg-slate-100 px-2 py-0.5 rounded border border-slate-200">
                  {{ ev.event_type }}
                </span>
                <div v-if="ev.external_event_id" class="text-[10px] text-slate-400 font-mono mt-0.5 truncate max-w-[140px]">
                  ID: {{ ev.external_event_id }}
                </div>
              </td>
              <td class="py-3 px-4">
                <div class="font-medium text-slate-800">{{ ev.endpoint_name }}</div>
                <div class="text-[11px] text-slate-400">{{ ev.project_name }}</div>
              </td>
              <td class="py-3 px-4">
                <Badge :status="ev.status" />
              </td>
              <td class="py-3 px-4 text-slate-600 font-medium">
                {{ ev.deliveries_count || 1 }}
              </td>
              <td class="py-3 px-4 text-slate-600 font-mono">
                {{ ev.last_duration_ms !== null && ev.last_duration_ms !== undefined ? `${ev.last_duration_ms} мс` : '—' }}
              </td>
              <td class="py-3 px-4 text-right">
                <span class="text-blue-600 hover:text-blue-800 font-medium">
                  Просмотр →
                </span>
              </td>
            </tr>
          </tbody>
        </table>

        <!-- Server-side Pagination Controls -->
        <Pagination
          :page="eventStore.pagination.page"
          :total="eventStore.pagination.total"
          :page-size="eventStore.pagination.page_size"
          :total-pages="eventStore.pagination.total_pages"
          @update:page="handlePageChange"
        />
      </div>

      <EmptyState
        v-else
        title="События не найдены"
        description="Отправьте первый вебхук на публичный URL вашего эндпоинта, чтобы увидеть входящие события."
      />
    </Card>
  </div>
</template>
