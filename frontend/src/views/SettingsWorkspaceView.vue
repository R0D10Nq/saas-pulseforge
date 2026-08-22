<script setup lang="ts">
import { ref, watch } from "vue"
import { useRouter } from "vue-router"
import { useWorkspaceStore } from "@/stores/workspace"
import { useNotificationStore } from "@/stores/notification"
import Card from "@/components/common/Card.vue"
import Button from "@/components/common/Button.vue"
import LoadingSpinner from "@/components/common/LoadingSpinner.vue"

const router = useRouter()
const workspaceStore = useWorkspaceStore()
const notificationStore = useNotificationStore()

const name = ref("")
const retentionDays = ref(30)
const isSaving = ref(false)

const loadData = () => {
  if (workspaceStore.currentWorkspace) {
    name.value = workspaceStore.currentWorkspace.name
    retentionDays.value = workspaceStore.currentWorkspace.retention_days
  }
}

watch(
  () => workspaceStore.currentWorkspace,
  () => loadData(),
  { immediate: true }
)

const handleSave = async () => {
  if (!workspaceStore.currentWorkspace) return
  isSaving.value = true
  try {
    await workspaceStore.updateWorkspace(name.value, retentionDays.value)
    notificationStore.success("Настройки пространства успешно сохранены")
  } catch (err: any) {
    notificationStore.error("Ошибка при сохранении настроек")
  } finally {
    isSaving.value = false
  }
}

const handleDelete = async () => {
  if (!confirm("Вы уверены, что хотите удалить рабочее пространство и все его данные?")) return
  try {
    await workspaceStore.deleteWorkspace()
    notificationStore.success("Рабочее пространство удалено")
    router.push("/dashboard")
  } catch (err: any) {
    notificationStore.error(err.response?.data?.error?.message || "Ошибка при удалении")
  }
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center gap-4 border-b border-slate-200 pb-4">
      <RouterLink
        to="/settings/workspace"
        class="text-xs font-semibold px-3 py-1.5 rounded-lg bg-blue-50 text-blue-700"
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
        class="text-xs font-semibold px-3 py-1.5 rounded-lg text-slate-600 hover:text-slate-900 hover:bg-slate-100"
      >
        Профиль
      </RouterLink>
    </div>

    <LoadingSpinner v-if="!workspaceStore.currentWorkspace" text="Загрузка настроек..." />

    <div v-else class="space-y-6 max-w-2xl">
      <Card title="Параметры рабочего пространства">
        <form class="space-y-4" @submit.prevent="handleSave">
          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
              Название
            </label>
            <input
              v-model="name"
              type="text"
              required
              :disabled="!workspaceStore.isAdmin"
              class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-slate-100"
            />
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
              Срок хранения событий (дней)
            </label>
            <input
              v-model.number="retentionDays"
              type="number"
              min="1"
              max="365"
              required
              :disabled="!workspaceStore.isAdmin"
              class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-slate-100"
            />
            <p class="text-[11px] text-slate-400 mt-1">
              События старше указанного срока автоматически очищаются фоновым процессом.
            </p>
          </div>

          <div v-if="workspaceStore.isAdmin" class="pt-2">
            <Button variant="primary" type="submit" :loading="isSaving">
              Сохранить изменения
            </Button>
          </div>
        </form>
      </Card>

      <!-- Danger Zone -->
      <Card v-if="workspaceStore.isOwner" title="Опасная зона">
        <div class="space-y-3">
          <p class="text-xs text-slate-600">
            Удаление рабочего пространства безвозвратно уничтожит все связанные проекты, эндпоинты, события и логи.
          </p>
          <Button variant="danger" @click="handleDelete">
            Удалить рабочее пространство
          </Button>
        </div>
      </Card>
    </div>
  </div>
</template>
