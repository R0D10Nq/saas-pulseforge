<script setup lang="ts">
export interface BreadcrumbItem {
  label: string
  to?: string
}

defineProps<{
  items: BreadcrumbItem[]
}>()
</script>

<template>
  <nav class="flex items-center text-xs text-slate-500 mb-4" aria-label="Хлебные крошки">
    <ol class="flex items-center space-x-2">
      <li v-for="(item, index) in items" :key="index" class="flex items-center">
        <svg
          v-if="index > 0"
          class="w-3.5 h-3.5 text-slate-300 mx-1 shrink-0"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
        </svg>

        <RouterLink
          v-if="item.to && index < items.length - 1"
          :to="item.to"
          class="hover:text-blue-600 font-medium transition-colors"
        >
          {{ item.label }}
        </RouterLink>
        <span v-else class="text-slate-800 font-semibold truncate max-w-xs">
          {{ item.label }}
        </span>
      </li>
    </ol>
  </nav>
</template>
