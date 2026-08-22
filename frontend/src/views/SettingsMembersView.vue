<script setup lang="ts">
import { ref, onMounted, watch } from "vue"
import { useWorkspaceStore } from "@/stores/workspace"
import { useNotificationStore } from "@/stores/notification"
import { WorkspaceRole } from "@/types"
import Card from "@/components/common/Card.vue"
import Button from "@/components/common/Button.vue"
import Badge from "@/components/common/Badge.vue"
import Modal from "@/components/common/Modal.vue"
import LoadingSpinner from "@/components/common/LoadingSpinner.vue"

const workspaceStore = useWorkspaceStore()
const notificationStore = useNotificationStore()

const isInviteModalOpen = ref(false)
const inviteEmail = ref("")
const inviteRole = ref<WorkspaceRole>("MEMBER")
const isSubmitting = ref(false)

const loadMembers = async () => {
  if (workspaceStore.currentWorkspace) {
    await workspaceStore.fetchMembers()
  }
}

const handleInvite = async () => {
  if (!inviteEmail.value) return
  isSubmitting.value = true
  try {
    await workspaceStore.addMember(inviteEmail.value, inviteRole.value)
    notificationStore.success("Участник успешно добавлен")
    isInviteModalOpen.value = false
    inviteEmail.value = ""
    inviteRole.value = "MEMBER"
  } catch (err: any) {
    notificationStore.error(err.response?.data?.error?.message || "Ошибка добавления участника")
  } finally {
    isSubmitting.value = false
  }
}

const handleRoleChange = async (userId: string, newRole: WorkspaceRole) => {
  try {
    await workspaceStore.updateMemberRole(userId, newRole)
    notificationStore.success("Роль обновлена")
  } catch (err: any) {
    notificationStore.error(err.response?.data?.error?.message || "Ошибка смены роли")
    await loadMembers()
  }
}

const handleRemoveMember = async (userId: string) => {
  if (!confirm("Удалить участника из пространства?")) return
  try {
    await workspaceStore.removeMember(userId)
    notificationStore.success("Участник удален")
  } catch (err: any) {
    notificationStore.error(err.response?.data?.error?.message || "Ошибка удаления")
  }
}

watch(
  () => workspaceStore.currentWorkspace?.id,
  () => loadMembers()
)

onMounted(() => {
  loadMembers()
})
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
        class="text-xs font-semibold px-3 py-1.5 rounded-lg bg-blue-50 text-blue-700"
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

    <div class="flex items-center justify-between flex-wrap gap-4">
      <div>
        <h2 class="text-lg font-bold text-slate-900">Участники пространства</h2>
        <p class="text-xs text-slate-500">Управление доступом и ролями (RBAC)</p>
      </div>

      <Button
        v-if="workspaceStore.isAdmin"
        variant="primary"
        @click="isInviteModalOpen = true"
      >
        <svg class="w-4 h-4 mr-1.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M18 9v3m0 0v3m0-3h3m-3 0h-3m-2-5a4 4 0 11-8 0 4 4 0 018 0zM3 20a6 6 0 0112 0v1H3v-1z" />
        </svg>
        <span>Пригласить участника</span>
      </Button>
    </div>

    <LoadingSpinner v-if="workspaceStore.isLoading" text="Загрузка списка участников..." />

    <!-- Members Table Card -->
    <Card v-else :no-padding="true">
      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs">
          <thead>
            <tr class="bg-slate-50/80 border-b border-slate-200 text-slate-500 font-semibold uppercase tracking-wider">
              <th class="py-3 px-4">Пользователь</th>
              <th class="py-3 px-4">Электронная почта</th>
              <th class="py-3 px-4">Роль</th>
              <th class="py-3 px-4 text-right">Действия</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr v-for="m in workspaceStore.members" :key="m.id" class="hover:bg-slate-50 transition-colors">
              <td class="py-3 px-4 font-bold text-slate-900">
                {{ m.user?.first_name || '' }} {{ m.user?.last_name || '' }}
              </td>
              <td class="py-3 px-4 font-mono text-slate-600">
                {{ m.user?.email }}
              </td>
              <td class="py-3 px-4">
                <select
                  v-if="workspaceStore.isAdmin && m.role !== 'OWNER'"
                  :value="m.role"
                  class="bg-white border border-slate-300 rounded px-2 py-1 text-xs text-slate-700 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  @change="(e) => handleRoleChange(m.user_id, (e.target as HTMLSelectElement).value as WorkspaceRole)"
                >
                  <option value="ADMIN">ADMIN (Администратор)</option>
                  <option value="MEMBER">MEMBER (Разработчик)</option>
                  <option value="VIEWER">VIEWER (Наблюдатель)</option>
                </select>
                <Badge v-else :status="m.role" />
              </td>
              <td class="py-3 px-4 text-right">
                <button
                  v-if="workspaceStore.isAdmin && m.role !== 'OWNER'"
                  type="button"
                  class="text-xs text-rose-600 hover:text-rose-800 font-semibold cursor-pointer"
                  @click="handleRemoveMember(m.user_id)"
                >
                  Исключить
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </Card>

    <!-- Invite Member Modal -->
    <Modal v-model="isInviteModalOpen" title="Приглашение участника">
      <form class="space-y-4" @submit.prevent="handleInvite">
        <div>
          <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
            Email пользователя
          </label>
          <input
            v-model="inviteEmail"
            type="email"
            required
            placeholder="colleague@company.ru"
            class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
            Роль в пространстве
          </label>
          <select
            v-model="inviteRole"
            class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="ADMIN">ADMIN — Полный доступ к проектам и эндпоинтам</option>
            <option value="MEMBER">MEMBER — Создание проектов, эндпоинтов и replay</option>
            <option value="VIEWER">VIEWER — Только просмотр событий и аналитики</option>
          </select>
        </div>

        <div class="flex justify-end gap-2.5 pt-2">
          <Button variant="outline" type="button" @click="isInviteModalOpen = false">
            Отмена
          </Button>
          <Button variant="primary" type="submit" :loading="isSubmitting">
            Отправить приглашение
          </Button>
        </div>
      </form>
    </Modal>
  </div>
</template>
