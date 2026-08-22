<script setup lang="ts">
import { ref, onMounted, watch } from "vue"
import { useWorkspaceStore } from "@/stores/workspace"
import { useAnalyticsStore } from "@/stores/analytics"
import Card from "@/components/common/Card.vue"
import MetricCard from "@/components/dashboard/MetricCard.vue"
import EventsChart from "@/components/dashboard/EventsChart.vue"
import EndpointHealthList from "@/components/dashboard/EndpointHealthList.vue"
import RecentFailures from "@/components/dashboard/RecentFailures.vue"
import LoadingSpinner from "@/components/common/LoadingSpinner.vue"
import EmptyState from "@/components/common/EmptyState.vue"

const workspaceStore = useWorkspaceStore()
const analyticsStore = useAnalyticsStore()
const selectedDays = ref(7)

const loadData = async () => {
  if (workspaceStore.currentWorkspace) {
    await analyticsStore.fetchOverview(workspaceStore.currentWorkspace.id, {
      days: selectedDays.value,
    })
  }
}

watch(
  () => workspaceStore.currentWorkspace?.id,
  () => {
    loadData()
  }
)

onMounted(async () => {
  await loadData()
})
</script>

<template>
  <div class="space-y-6">
    <!-- Top Bar: Title & Filter Controls -->
    <div class="flex items-center justify-between flex-wrap gap-4">
      <div>
        <h1 class="text-xl font-bold text-slate-900 tracking-tight">Обзор мониторинга</h1>
        <p class="text-xs text-slate-500 mt-0.5">
          Аналитика доставки и здоровье вебхук-интеграций
        </p>
      </div>

      <div class="flex items-center gap-2 bg-white p-1 rounded-lg border border-slate-200 shadow-sm text-xs font-medium">
        <button
          type="button"
          :class="[
            'px-3 py-1.5 rounded-md transition-colors',
            selectedDays === 7 ? 'bg-blue-600 text-white font-semibold shadow-sm' : 'text-slate-600 hover:text-slate-900',
          ]"
          @click="selectedDays = 7; loadData()"
        >
          7 дней
        </button>
        <button
          type="button"
          :class="[
            'px-3 py-1.5 rounded-md transition-colors',
            selectedDays === 30 ? 'bg-blue-600 text-white font-semibold shadow-sm' : 'text-slate-600 hover:text-slate-900',
          ]"
          @click="selectedDays = 30; loadData()"
        >
          30 дней
        </button>
      </div>
    </div>

    <!-- Loading State -->
    <LoadingSpinner v-if="analyticsStore.isLoading && !analyticsStore.overview" text="Загрузка аналитики..." />

    <div v-else-if="analyticsStore.overview" class="space-y-6">
      <!-- 1. Key Metrics Cards Grid -->
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          label="Всего событий"
          :value="analyticsStore.overview.summary.total_events"
          icon-path="M13 10V3L4 14h7v7l9-11h-7z"
          variant="blue"
        />
        <MetricCard
          label="Успешность (Success Rate)"
          :value="`${analyticsStore.overview.summary.success_rate}%`"
          icon-path="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
          variant="emerald"
        />
        <MetricCard
          label="Сбои доставки"
          :value="analyticsStore.overview.summary.failed_deliveries"
          icon-path="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          variant="rose"
        />
        <MetricCard
          label="Среднее время ответа"
          :value="analyticsStore.overview.summary.avg_response_time_ms"
          unit="мс"
          icon-path="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
          variant="indigo"
        />
      </div>

      <!-- 2. Chart Section -->
      <Card title="Динамика трафика и доставок" subtitle="Распределение входящих событий и доставок по дням">
        <EventsChart :data="analyticsStore.overview.daily_chart" />
      </Card>

      <!-- 3. Bottom Grid: Endpoint Health & Recent Failures -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <!-- Endpoint Health -->
        <Card title="Здоровье эндпоинтов" subtitle="Статус доступности за последние 24 часа">
          <EndpointHealthList
            v-if="analyticsStore.overview.endpoint_health.length > 0"
            :endpoints="analyticsStore.overview.endpoint_health"
          />
          <div v-else class="text-xs text-slate-400 py-6 text-center italic">
            Эндпоинты еще не созданы.
          </div>
        </Card>

        <!-- Recent Failures -->
        <Card title="Последние ошибки доставки" subtitle="Журнал последних неудачных попыток">
          <RecentFailures
            v-if="analyticsStore.overview.recent_failures.length > 0"
            :failures="analyticsStore.overview.recent_failures"
          />
          <div v-else class="text-xs text-slate-500 py-8 text-center flex flex-col items-center gap-2">
            <svg class="w-8 h-8 text-emerald-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span>Ошибок доставки за выбранный период не зафиксировано</span>
          </div>
        </Card>
      </div>
    </div>

    <!-- Empty State -->
    <EmptyState
      v-else
      title="Нет данных для отображения"
      description="Создайте проект и подключите эндпоинт, чтобы начать мониторинг вебхуков."
    />
  </div>
</template>
