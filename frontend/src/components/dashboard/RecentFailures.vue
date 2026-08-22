<script setup lang="ts">
import { RecentFailureItem } from "@/types"

defineProps<{
  failures: RecentFailureItem[]
}>()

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
  <div class="overflow-x-auto">
    <table class="w-full text-left text-xs">
      <thead>
        <tr class="border-b border-slate-100 text-slate-400 font-semibold uppercase tracking-wider">
          <th class="pb-3 px-3">Время</th>
          <th class="pb-3 px-3">Эндпоинт</th>
          <th class="pb-3 px-3">HTTP Код</th>
          <th class="pb-3 px-3">Ошибка</th>
          <th class="pb-3 px-3 text-right">Детали</th>
        </tr>
      </thead>
      <tbody class="divide-y divide-slate-100">
        <tr v-for="f in failures" :key="f.event_id" class="hover:bg-slate-50/80 transition-colors">
          <td class="py-3 px-3 text-slate-500 font-mono">
            {{ formatTime(f.received_at) }}
          </td>
          <td class="py-3 px-3">
            <div class="font-medium text-slate-900">{{ f.endpoint_name }}</div>
            <div class="text-[11px] text-slate-400">{{ f.project_name }}</div>
          </td>
          <td class="py-3 px-3 font-mono font-semibold text-rose-600">
            {{ f.response_status ? `HTTP ${f.response_status}` : 'Сбой сети' }}
          </td>
          <td class="py-3 px-3 text-slate-600 max-w-xs truncate" :title="f.error_message || ''">
            {{ f.error_message || 'Неизвестная ошибка доставки' }}
          </td>
          <td class="py-3 px-3 text-right">
            <RouterLink
              :to="`/events/${f.event_id}`"
              class="text-blue-600 hover:text-blue-800 font-medium hover:underline"
            >
              Событие
            </RouterLink>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
