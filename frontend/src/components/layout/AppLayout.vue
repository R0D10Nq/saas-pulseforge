<script setup lang="ts">
import { onMounted } from "vue"
import Sidebar from "./Sidebar.vue"
import Header from "./Header.vue"
import Toast from "@/components/common/Toast.vue"
import { useWorkspaceStore } from "@/stores/workspace"

const workspaceStore = useWorkspaceStore()

onMounted(async () => {
  if (workspaceStore.workspaces.length === 0) {
    await workspaceStore.fetchWorkspaces()
  }
})
</script>

<template>
  <div class="flex h-screen w-screen overflow-hidden bg-slate-50">
    <!-- Left Sidebar -->
    <Sidebar />

    <!-- Main Content Area -->
    <div class="flex-1 flex flex-col min-w-0 overflow-hidden">
      <Header />

      <main class="flex-1 overflow-y-auto p-8">
        <div class="max-w-7xl mx-auto space-y-6">
          <RouterView />
        </div>
      </main>
    </div>

    <!-- Global Notifications -->
    <Toast />
  </div>
</template>
