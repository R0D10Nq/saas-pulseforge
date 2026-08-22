<script setup lang="ts">
const props = defineProps<{
  page: number
  total: number
  pageSize: number
  totalPages: number
}>()

const emit = defineEmits<{
  (e: "update:page", newPage: number): void
}>()

const setPage = (p: number) => {
  if (p >= 1 && p <= props.totalPages && p !== props.page) {
    emit("update:page", p)
  }
}
</script>

<template>
  <div class="flex items-center justify-between px-4 py-3 bg-white border-t border-slate-200 sm:px-6">
    <div class="text-xs text-slate-500">
      Показано
      <span class="font-semibold text-slate-700">{{ (page - 1) * pageSize + 1 }}</span>
      —
      <span class="font-semibold text-slate-700">{{ Math.min(page * pageSize, total) }}</span>
      из
      <span class="font-semibold text-slate-700">{{ total }}</span>
      событий
    </div>

    <div class="flex items-center gap-1.5">
      <button
        type="button"
        :disabled="page <= 1"
        class="px-2.5 py-1.5 rounded-md border border-slate-300 bg-white text-xs font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer transition-colors"
        @click="setPage(page - 1)"
      >
        Назад
      </button>

      <span class="px-3 py-1.5 text-xs text-slate-600 font-medium">
        {{ page }} / {{ Math.max(1, totalPages) }}
      </span>

      <button
        type="button"
        :disabled="page >= totalPages"
        class="px-2.5 py-1.5 rounded-md border border-slate-300 bg-white text-xs font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer transition-colors"
        @click="setPage(page + 1)"
      >
        Вперед
      </button>
    </div>
  </div>
</template>
