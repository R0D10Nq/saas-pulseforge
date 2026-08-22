<script setup lang="ts">
import { Delivery } from "@/types"
import Badge from "@/components/common/Badge.vue"

defineProps<{
  deliveries: Delivery[]
}>()

const formatTime = (ts: string) => {
  try {
    const d = new Date(ts)
    return d.toLocaleString("ru-RU", {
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
  <div class="space-y-4">
    <div v-if="deliveries.length === 0" class="text-xs text-slate-500 py-4 text-center">
      Нет записей о доставке.
    </div>

    <div v-else class="relative border-l-2 border-slate-200 ml-4 space-y-6 py-2">
      <div
        v-for="d in deliveries"
        :key="d.id"
        class="relative pl-6"
      >
        <!-- Marker point -->
        <div
          :class="[
            'absolute -left-2 top-1.5 w-3.5 h-3.5 rounded-full border-2 bg-white',
            d.status === 'SUCCESS' ? 'border-emerald-500 bg-emerald-50' : '',
            d.status === 'FAILED' ? 'border-rose-500 bg-rose-50' : '',
            d.status === 'PENDING' || d.status === 'RETRYING' ? 'border-blue-500 bg-blue-50' : '',
          ]"
        ></div>

        <!-- Delivery item card -->
        <div class="bg-slate-50 border border-slate-200 rounded-xl p-4 space-y-3">
          <div class="flex items-center justify-between flex-wrap gap-2">
            <div class="flex items-center gap-2">
              <span class="text-xs font-bold text-slate-800">
                Попытка #{{ d.attempt_number }}
              </span>
              <Badge :status="d.status" />
              <span
                v-if="d.is_manual_replay"
                class="text-[10px] uppercase font-semibold px-1.5 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200"
              >
                Replay
              </span>
            </div>

            <div class="flex items-center gap-3 text-xs text-slate-500 font-mono">
              <span v-if="d.duration_ms !== null && d.duration_ms !== undefined">
                {{ d.duration_ms }} мс
              </span>
              <span>{{ formatTime(d.started_at) }}</span>
            </div>
          </div>

          <!-- HTTP status or error -->
          <div class="flex items-center gap-3 text-xs">
            <span class="font-medium text-slate-500">Ответ сервера:</span>
            <span
              :class="[
                'font-mono font-bold px-2 py-0.5 rounded',
                d.response_status && d.response_status >= 200 && d.response_status < 300
                  ? 'bg-emerald-100 text-emerald-800'
                  : 'bg-rose-100 text-rose-800',
              ]"
            >
              {{ d.response_status ? `HTTP ${d.response_status}` : 'Сетевой сбой / Таймаут' }}
            </span>
          </div>

          <!-- Error message if any -->
          <div v-if="d.error_message" class="text-xs text-rose-700 font-medium bg-rose-50/80 p-2.5 rounded-lg border border-rose-200">
            {{ d.error_message }}
          </div>

          <!-- Response body preview -->
          <div v-if="d.response_body" class="space-y-1">
            <span class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">Тело ответа:</span>
            <pre class="text-xs font-mono bg-slate-900 text-slate-200 p-3 rounded-lg overflow-x-auto max-h-40 leading-relaxed">{{ d.response_body }}</pre>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
