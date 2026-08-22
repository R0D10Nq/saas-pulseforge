<script setup lang="ts">
import { computed } from "vue"

const props = withDefaults(
  defineProps<{
    variant?: "primary" | "secondary" | "danger" | "outline" | "ghost"
    size?: "sm" | "md" | "lg"
    disabled?: boolean
    loading?: boolean
    type?: "button" | "submit" | "reset"
  }>(),
  {
    variant: "primary",
    size: "md",
    disabled: false,
    loading: false,
    type: "button",
  }
)

const variantClasses = computed(() => {
  switch (props.variant) {
    case "primary":
      return "bg-blue-600 hover:bg-blue-700 text-white shadow-sm border border-transparent focus:ring-blue-500"
    case "secondary":
      return "bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-200 focus:ring-slate-400"
    case "danger":
      return "bg-rose-600 hover:bg-rose-700 text-white shadow-sm border border-transparent focus:ring-rose-500"
    case "outline":
      return "bg-white hover:bg-slate-50 text-slate-700 border border-slate-300 shadow-sm focus:ring-blue-500"
    case "ghost":
      return "bg-transparent hover:bg-slate-100 text-slate-600 focus:ring-slate-400"
    default:
      return "bg-blue-600 text-white"
  }
})

const sizeClasses = computed(() => {
  switch (props.size) {
    case "sm":
      return "px-2.5 py-1.5 text-xs font-medium rounded-md gap-1.5"
    case "lg":
      return "px-4 py-2.5 text-base font-medium rounded-lg gap-2"
    default:
      return "px-3.5 py-2 text-sm font-medium rounded-lg gap-2"
  }
})
</script>

<template>
  <button
    :type="type"
    :disabled="disabled || loading"
    :class="[
      'inline-flex items-center justify-center font-medium transition-all duration-150 focus:outline-none focus:ring-2 focus:ring-offset-1 disabled:opacity-50 disabled:cursor-not-allowed',
      variantClasses,
      sizeClasses,
    ]"
  >
    <svg
      v-if="loading"
      class="animate-spin -ml-1 mr-2 h-4 w-4 text-current"
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
    >
      <circle
        class="opacity-25"
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        stroke-width="4"
      ></circle>
      <path
        class="opacity-75"
        fill="currentColor"
        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
      ></path>
    </svg>
    <slot />
  </button>
</template>
