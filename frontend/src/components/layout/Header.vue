<script setup lang="ts">
import { computed } from "vue"
import { useRoute } from "vue-router"
import { useWorkspaceStore } from "@/stores/workspace"

const route = useRoute()
const workspaceStore = useWorkspaceStore()

const pageTitle = computed(() => {
  return (route.meta?.title as string) || "PulseForge"
})
</script>

<template>
  <header class="h-16 bg-white border-b border-slate-200 px-8 flex items-center justify-between shrink-0">
    <div class="flex items-center gap-4">
      <h2 class="text-lg font-semibold text-slate-800 tracking-tight">
        {{ pageTitle }}
      </h2>
    </div>

    <div class="flex items-center gap-3">
      <!-- Active Workspace Badge -->
      <div
        v-if="workspaceStore.currentWorkspace"
        class="flex items-center gap-2 px-3 py-1 bg-slate-100 border border-slate-200 rounded-lg text-xs font-medium text-slate-700"
      >
        <span class="w-2 h-2 rounded-full bg-emerald-500"></span>
        <span>{{ workspaceStore.currentWorkspace.name }}</span>
        <span class="text-[10px] text-slate-400 uppercase font-bold tracking-wider">
          ({{ workspaceStore.currentRole }})
        </span>
      </div>
    </div>
  </header>
</template>
