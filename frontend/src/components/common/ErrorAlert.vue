<script setup lang="ts">
defineProps<{
  message: string
  retryable?: boolean
}>()

const emit = defineEmits<{
  (e: "retry"): void
}>()
</script>

<template>
  <div class="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 flex items-start justify-between gap-3">
    <div class="flex items-start gap-3">
      <svg class="w-5 h-5 text-rose-600 mt-0.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
      <div class="text-sm font-medium">
        {{ message }}
      </div>
    </div>
    <button
      v-if="retryable"
      type="button"
      class="text-xs font-semibold text-rose-700 hover:text-rose-900 underline shrink-0 cursor-pointer"
      @click="emit('retry')"
    >
      Повторить попытку
    </button>
  </div>
</template>
