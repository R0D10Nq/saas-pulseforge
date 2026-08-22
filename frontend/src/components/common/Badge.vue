<script setup lang="ts">
import { computed } from "vue"

const props = defineProps<{
  variant?: "success" | "danger" | "warning" | "info" | "neutral" | "primary"
  status?: string
}>()

const computedVariant = computed(() => {
  if (props.variant) return props.variant

  const s = (props.status || "").toUpperCase()
  if (["SUCCESS", "DELIVERED", "HEALTHY", "ACCEPTED", "ACTIVE"].includes(s)) {
    return "success"
  }
  if (["FAILED", "DOWN", "ERROR", "DISABLED"].includes(s)) {
    return "danger"
  }
  if (["RETRYING", "DEGRADED", "PARTIAL_FAILURE", "WARNING"].includes(s)) {
    return "warning"
  }
  if (["PROCESSING", "PENDING"].includes(s)) {
    return "info"
  }
  if (["OWNER", "ADMIN"].includes(s)) {
    return "primary"
  }
  return "neutral"
})

const variantClasses = computed(() => {
  switch (computedVariant.value) {
    case "success":
      return "bg-emerald-50 text-emerald-700 border-emerald-200"
    case "danger":
      return "bg-rose-50 text-rose-700 border-rose-200"
    case "warning":
      return "bg-amber-50 text-amber-700 border-amber-200"
    case "info":
      return "bg-sky-50 text-sky-700 border-sky-200"
    case "primary":
      return "bg-indigo-50 text-indigo-700 border-indigo-200"
    default:
      return "bg-slate-100 text-slate-700 border-slate-200"
  }
})
</script>

<template>
  <span
    :class="[
      'inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium border tracking-wide select-none',
      variantClasses,
    ]"
  >
    <slot>{{ status }}</slot>
  </span>
</template>
