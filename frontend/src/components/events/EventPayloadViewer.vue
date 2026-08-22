<script setup lang="ts">
import JsonViewer from "@/components/common/JsonViewer.vue"

defineProps<{
  payload: any
  rawBody?: string | null
  headers: Record<string, any>
}>()
</script>

<template>
  <div class="space-y-6">
    <!-- Payload Section -->
    <div class="space-y-2">
      <h4 class="text-xs font-semibold text-slate-500 uppercase tracking-wider">Тело запроса (Payload)</h4>
      <JsonViewer
        v-if="payload !== null && payload !== undefined"
        :data="payload"
        title="Parsed JSON Body"
      />
      <div v-else-if="rawBody" class="rounded-xl border border-slate-200 bg-slate-900 text-slate-100 p-4 font-mono text-xs overflow-x-auto">
        <pre class="text-slate-200">{{ rawBody }}</pre>
      </div>
      <div v-else class="text-xs text-slate-400 italic py-2">
        Тело запроса отсутствует.
      </div>
    </div>

    <!-- Headers Section -->
    <div class="space-y-2">
      <h4 class="text-xs font-semibold text-slate-500 uppercase tracking-wider">Заголовки HTTP (Headers)</h4>
      <JsonViewer
        :data="headers"
        title="HTTP Headers"
        :default-expanded="false"
      />
    </div>
  </div>
</template>
