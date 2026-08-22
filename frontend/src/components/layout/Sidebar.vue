<script setup lang="ts">
import { useRoute, useRouter } from "vue-router"
import { useWorkspaceStore } from "@/stores/workspace"
import { useAuthStore } from "@/stores/auth"

const route = useRoute()
const router = useRouter()
const workspaceStore = useWorkspaceStore()
const authStore = useAuthStore()

const navigation = [
  {
    name: "Дашборд",
    href: "/dashboard",
    iconPath: "M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6",
  },
  {
    name: "События",
    href: "/events",
    iconPath: "M13 10V3L4 14h7v7l9-11h-7z",
  },
  {
    name: "Проекты",
    href: "/projects",
    iconPath: "M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z",
  },
  {
    name: "Эндпоинты",
    href: "/endpoints",
    iconPath: "M8 9l3 3-3 3m5 0h3M5 20h14a2 2 0 002-2V6a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z",
  },
  {
    name: "Журнал аудита",
    href: "/audit-log",
    iconPath: "M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z",
  },
  {
    name: "Настройки",
    href: "/settings/workspace",
    iconPath: "M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z M15 12a3 3 0 11-6 0 3 3 0 016 0z",
  },
]

const isCurrentRoute = (path: string) => {
  if (path === "/settings/workspace") {
    return route.path.startsWith("/settings")
  }
  return route.path === path || route.path.startsWith(path + "/")
}

const handleLogout = async () => {
  await authStore.logout()
  router.push("/login")
}
</script>

<template>
  <aside class="w-64 bg-slate-900 text-slate-300 flex flex-col shrink-0 border-r border-slate-800 select-none">
    <!-- Brand Header -->
    <div class="h-16 px-6 flex items-center gap-3 border-b border-slate-800">
      <div class="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center text-white font-bold tracking-wider">
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M13 10V3L4 14h7v7l9-11h-7z" />
        </svg>
      </div>
      <div>
        <h1 class="text-sm font-bold text-white tracking-wide">PulseForge</h1>
        <span class="text-[10px] uppercase font-semibold text-slate-400">Webhook Monitor</span>
      </div>
    </div>

    <!-- Workspace Selector Dropdown -->
    <div class="p-3 border-b border-slate-800/80">
      <div class="text-[11px] font-semibold text-slate-400 uppercase tracking-wider px-3 mb-1.5">
        Рабочее пространство
      </div>
      <div class="px-2">
        <select
          v-if="workspaceStore.workspaces.length > 0"
          :value="workspaceStore.currentWorkspace?.id"
          class="w-full bg-slate-800 border border-slate-700 text-slate-200 text-xs rounded-lg px-2.5 py-1.5 focus:outline-none focus:ring-1 focus:ring-blue-500 cursor-pointer"
          @change="(e) => {
            const val = (e.target as HTMLSelectElement).value
            const ws = workspaceStore.workspaces.find(w => w.id === val)
            if (ws) workspaceStore.setCurrentWorkspace(ws)
          }"
        >
          <option
            v-for="ws in workspaceStore.workspaces"
            :key="ws.id"
            :value="ws.id"
          >
            {{ ws.name }} ({{ ws.role }})
          </option>
        </select>
      </div>
    </div>

    <!-- Main Navigation Menu -->
    <nav class="flex-1 p-3 space-y-1 overflow-y-auto">
      <RouterLink
        v-for="item in navigation"
        :key="item.name"
        :to="item.href"
        :class="[
          'flex items-center gap-3 px-3 py-2 text-xs font-medium rounded-lg transition-colors',
          isCurrentRoute(item.href)
            ? 'bg-blue-600 text-white font-semibold shadow-sm'
            : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60',
        ]"
      >
        <svg class="w-4 h-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" :d="item.iconPath" />
        </svg>
        <span>{{ item.name }}</span>
      </RouterLink>
    </nav>

    <!-- User Profile & Logout Footer -->
    <div class="p-3 border-t border-slate-800 flex items-center justify-between">
      <div class="flex items-center gap-2.5 overflow-hidden px-2">
        <div class="w-7 h-7 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center text-xs font-medium text-slate-300">
          {{ authStore.user?.first_name ? authStore.user.first_name[0].toUpperCase() : 'U' }}
        </div>
        <div class="truncate">
          <p class="text-xs font-medium text-slate-200 truncate">
            {{ authStore.user?.first_name || authStore.user?.email || 'Пользователь' }}
          </p>
          <p class="text-[10px] text-slate-400 truncate">
            {{ authStore.user?.email }}
          </p>
        </div>
      </div>

      <button
        type="button"
        title="Выйти из системы"
        class="text-slate-400 hover:text-rose-400 p-1.5 rounded-md hover:bg-slate-800 transition-colors"
        @click="handleLogout"
      >
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
        </svg>
      </button>
    </div>
  </aside>
</template>
