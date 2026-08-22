<script setup lang="ts">
import { ref, computed } from "vue"
import { useNotificationStore } from "@/stores/notification"

const props = defineProps<{
  data: any
  title?: string
  defaultExpanded?: boolean
}>()

const notificationStore = useNotificationStore()
const isExpanded = ref(props.defaultExpanded ?? true)
const isCopied = ref(false)

const formattedJson = computed(() => {
  if (props.data === undefined || props.data === null) return "null"
  if (typeof props.data === "string") {
    try {
      const parsed = JSON.parse(props.data)
      return JSON.stringify(parsed, null, 2)
    } catch {
      return props.data
    }
  }
  return JSON.stringify(props.data, null, 2)
})

const copyToClipboard = async () => {
  try {
    await navigator.clipboard.writeText(formattedJson.value)
    isCopied.value = true
    notificationStore.success("Скопировано в буфер обмена")
    setTimeout(() => {
      isCopied.value = false
    }, 2000)
  } catch {
    notificationStore.error("Не удалось скопировать")
  }
}
</script>

<template>
  <div class="rounded-xl border border-slate-200 bg-slate-900 text-slate-100 overflow-hidden font-mono text-xs shadow-inner">
    <!-- Header bar -->
    <div class="px-4 py-2.5 bg-slate-950/80 border-b border-slate-800 flex items-center justify-between">
      <span class="font-medium text-slate-300">{{ title || "JSON Payload" }}</span>
      <div class="flex items-center gap-2">
        <button
          type="button"
          class="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white transition-colors"
          @click="isExpanded = !isExpanded"
        >
          {{ isExpanded ? "Свернуть" : "Развернуть" }}
        </button>
        <button
          type="button"
          class="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white transition-colors flex items-center gap-1"
          @click="copyToClipboard"
        >
          <svg v-if="!isCopied" class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2v-1M8 5a2 2 0 002 2h2a2 2 0 002-2M8 5a2 2 0 012-2h2a2 2 0 012 2m0 0h2a2 2 0 012 2v3m2 4H10m0 0l3-3m-3 3l3 3" />
          </svg>
          <svg v-else class="w-3.5 h-3.5 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
          </svg>
          <span>{{ isCopied ? "Скопировано" : "Копировать" }}</span>
        </button>
      </div>
    </div>

    <!-- Preformatted code container (Safe: no v-html) -->
    <div v-show="isExpanded" class="p-4 overflow-x-auto max-h-96 leading-relaxed select-text">
      <pre class="text-slate-200"><code>{{ formattedJson }}</code></pre>
    </div>
  </div>
</template>
