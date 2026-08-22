<script setup lang="ts">
import { useAuthStore } from "@/stores/auth"
import Card from "@/components/common/Card.vue"

const authStore = useAuthStore()
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center gap-4 border-b border-slate-200 pb-4">
      <RouterLink
        to="/settings/workspace"
        class="text-xs font-semibold px-3 py-1.5 rounded-lg text-slate-600 hover:text-slate-900 hover:bg-slate-100"
      >
        Рабочее пространство
      </RouterLink>
      <RouterLink
        to="/settings/members"
        class="text-xs font-semibold px-3 py-1.5 rounded-lg text-slate-600 hover:text-slate-900 hover:bg-slate-100"
      >
        Команда и участники
      </RouterLink>
      <RouterLink
        to="/settings/profile"
        class="text-xs font-semibold px-3 py-1.5 rounded-lg bg-blue-50 text-blue-700"
      >
        Профиль
      </RouterLink>
    </div>

    <div class="max-w-xl">
      <Card title="Данные учетной записи">
        <dl class="divide-y divide-slate-100 text-xs">
          <div class="py-3 flex justify-between">
            <dt class="text-slate-500 font-medium">Электронная почта</dt>
            <dd class="font-mono text-slate-900 font-semibold">{{ authStore.user?.email }}</dd>
          </div>
          <div class="py-3 flex justify-between">
            <dt class="text-slate-500 font-medium">Имя</dt>
            <dd class="text-slate-900 font-semibold">{{ authStore.user?.first_name || '—' }}</dd>
          </div>
          <div class="py-3 flex justify-between">
            <dt class="text-slate-500 font-medium">Фамилия</dt>
            <dd class="text-slate-900 font-semibold">{{ authStore.user?.last_name || '—' }}</dd>
          </div>
          <div class="py-3 flex justify-between">
            <dt class="text-slate-500 font-medium">Статус аккаунта</dt>
            <dd class="text-emerald-700 font-bold">Активен</dd>
          </div>
        </dl>
      </Card>
    </div>
  </div>
</template>
