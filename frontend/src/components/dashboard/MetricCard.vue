<script setup lang="ts">
defineProps<{
  label: string
  value: string | number
  unit?: string
  change?: string
  trend?: "up" | "down" | "neutral"
  iconPath?: string
  variant?: "blue" | "emerald" | "rose" | "amber" | "indigo"
}>()
</script>

<template>
  <div class="bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex items-start justify-between">
    <div class="space-y-1">
      <p class="text-xs font-semibold text-slate-500 uppercase tracking-wider">{{ label }}</p>
      <div class="flex items-baseline gap-1.5">
        <span class="text-2xl font-bold text-slate-900 tracking-tight">{{ value }}</span>
        <span v-if="unit" class="text-xs font-medium text-slate-500">{{ unit }}</span>
      </div>
      <p v-if="change" class="text-xs text-slate-500 mt-1">
        {{ change }}
      </p>
    </div>

    <div
      v-if="iconPath"
      :class="[
        'w-10 h-10 rounded-lg flex items-center justify-center shrink-0',
        variant === 'emerald' ? 'bg-emerald-50 text-emerald-600' : '',
        variant === 'rose' ? 'bg-rose-50 text-rose-600' : '',
        variant === 'amber' ? 'bg-amber-50 text-amber-600' : '',
        variant === 'indigo' ? 'bg-indigo-50 text-indigo-600' : '',
        !variant || variant === 'blue' ? 'bg-blue-50 text-blue-600' : '',
      ]"
    >
      <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" :d="iconPath" />
      </svg>
    </div>
  </div>
</template>
