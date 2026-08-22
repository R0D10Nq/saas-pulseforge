<script setup lang="ts">
import { computed } from "vue"
import { DailyChartPoint } from "@/types"

const props = defineProps<{
  data: DailyChartPoint[]
}>()

const maxEvents = computed(() => {
  if (!props.data || props.data.length === 0) return 10
  const max = Math.max(...props.data.map((d) => d.total_events))
  return max > 0 ? max : 10
})

const formatDate = (dateStr: string) => {
  try {
    const d = new Date(dateStr)
    return d.toLocaleDateString("ru-RU", { day: "numeric", month: "short" })
  } catch {
    return dateStr
  }
}
</script>

<template>
  <div class="space-y-4">
    <!-- Legend -->
    <div class="flex items-center justify-end gap-5 text-xs text-slate-600 font-medium">
      <div class="flex items-center gap-1.5">
        <span class="w-3 h-3 rounded-sm bg-blue-500"></span>
        <span>Всего событий</span>
      </div>
      <div class="flex items-center gap-1.5">
        <span class="w-3 h-3 rounded-sm bg-emerald-500"></span>
        <span>Успешно доставлено</span>
      </div>
      <div class="flex items-center gap-1.5">
        <span class="w-3 h-3 rounded-sm bg-rose-500"></span>
        <span>Ошибки</span>
      </div>
    </div>

    <!-- Bar Chart Container -->
    <div class="h-64 flex items-end gap-3 pt-6 pb-2 px-2 border-b border-slate-100">
      <div
        v-for="item in data"
        :key="item.date"
        class="flex-1 flex flex-col items-center h-full justify-end group relative"
      >
        <!-- Tooltip -->
        <div
          class="absolute -top-14 opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none z-10 bg-slate-900 text-white text-[11px] rounded-md py-1 px-2.5 shadow-md whitespace-nowrap"
        >
          <div class="font-semibold">{{ formatDate(item.date) }}</div>
          <div>Всего: {{ item.total_events }} | Успешно: {{ item.successful_deliveries }} | Ошибок: {{ item.failed_deliveries }}</div>
          <div v-if="item.avg_latency_ms > 0">Ср. задержка: {{ item.avg_latency_ms }}мс</div>
        </div>

        <!-- Stacked Bars -->
        <div class="w-full max-w-[42px] flex items-end justify-center gap-1 h-full">
          <!-- Total Events Bar -->
          <div
            class="w-full bg-blue-100 hover:bg-blue-200 rounded-t transition-all relative flex flex-col justify-end overflow-hidden"
            :style="{ height: `${Math.max(4, (item.total_events / maxEvents) * 100)}%` }"
          >
            <div
              class="w-full bg-emerald-500 rounded-t"
              :style="{ height: item.total_events > 0 ? `${(item.successful_deliveries / item.total_events) * 100}%` : '0%' }"
            ></div>
          </div>
        </div>

        <!-- Date Label -->
        <span class="text-[11px] text-slate-400 mt-2 font-medium">
          {{ formatDate(item.date) }}
        </span>
      </div>
    </div>
  </div>
</template>
