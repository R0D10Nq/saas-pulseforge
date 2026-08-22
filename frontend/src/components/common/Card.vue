<script setup lang="ts">
defineProps<{
  title?: string
  subtitle?: string
  noPadding?: boolean
}>()
</script>

<template>
  <div class="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden transition-shadow">
    <div
      v-if="title || subtitle || $slots.header || $slots.actions"
      class="px-5 py-4 border-b border-slate-100 flex items-center justify-between gap-4"
    >
      <div>
        <slot name="header">
          <h3 v-if="title" class="text-base font-semibold text-slate-900 leading-tight">
            {{ title }}
          </h3>
          <p v-if="subtitle" class="text-xs text-slate-500 mt-0.5">
            {{ subtitle }}
          </p>
        </slot>
      </div>
      <div v-if="$slots.actions" class="flex items-center gap-2">
        <slot name="actions" />
      </div>
    </div>

    <div :class="noPadding ? '' : 'p-5'">
      <slot />
    </div>

    <div v-if="$slots.footer" class="px-5 py-3 bg-slate-50 border-t border-slate-100 rounded-b-xl">
      <slot name="footer" />
    </div>
  </div>
</template>
