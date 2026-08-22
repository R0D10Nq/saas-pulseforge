<script setup lang="ts">
import { EndpointHealthItem } from "@/types"
import Badge from "@/components/common/Badge.vue"

defineProps<{
  endpoints: EndpointHealthItem[]
}>()
</script>

<template>
  <div class="overflow-x-auto">
    <table class="w-full text-left text-xs">
      <thead>
        <tr class="border-b border-slate-100 text-slate-400 font-semibold uppercase tracking-wider">
          <th class="pb-3 px-3">Эндпоинт</th>
          <th class="pb-3 px-3">Проект</th>
          <th class="pb-3 px-3">Статус здоровья</th>
          <th class="pb-3 px-3">Успешность (24ч)</th>
          <th class="pb-3 px-3">Ср. задержка</th>
          <th class="pb-3 px-3 text-right">Действия</th>
        </tr>
      </thead>
      <tbody class="divide-y divide-slate-100">
        <tr v-for="ep in endpoints" :key="ep.id" class="hover:bg-slate-50/80 transition-colors">
          <td class="py-3 px-3">
            <div class="font-medium text-slate-900">{{ ep.name }}</div>
            <div class="text-[11px] text-slate-400 font-mono truncate max-w-xs">{{ ep.target_url }}</div>
          </td>
          <td class="py-3 px-3 text-slate-600 font-medium">
            {{ ep.project_name }}
          </td>
          <td class="py-3 px-3">
            <Badge :status="ep.health_status" />
          </td>
          <td class="py-3 px-3 font-medium text-slate-700">
            {{ ep.total_events_24h > 0 ? `${ep.success_rate_24h}%` : 'Нет событий' }}
          </td>
          <td class="py-3 px-3 text-slate-600 font-mono">
            {{ ep.avg_latency_ms_24h > 0 ? `${ep.avg_latency_ms_24h} мс` : '—' }}
          </td>
          <td class="py-3 px-3 text-right">
            <RouterLink
              :to="`/endpoints/${ep.id}`"
              class="text-blue-600 hover:text-blue-800 font-medium text-xs hover:underline"
            >
              Открыть
            </RouterLink>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
