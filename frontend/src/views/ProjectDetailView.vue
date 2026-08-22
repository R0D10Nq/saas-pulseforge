<script setup lang="ts">
import { ref, computed, onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import { useWorkspaceStore } from "@/stores/workspace"
import { useProjectStore } from "@/stores/project"
import { useEndpointStore } from "@/stores/endpoint"
import { useNotificationStore } from "@/stores/notification"
import Card from "@/components/common/Card.vue"
import Button from "@/components/common/Button.vue"
import Modal from "@/components/common/Modal.vue"
import Breadcrumbs from "@/components/layout/Breadcrumbs.vue"
import LoadingSpinner from "@/components/common/LoadingSpinner.vue"
import EmptyState from "@/components/common/EmptyState.vue"

const route = useRoute()
const router = useRouter()
const workspaceStore = useWorkspaceStore()
const projectStore = useProjectStore()
const endpointStore = useEndpointStore()
const notificationStore = useNotificationStore()

const projectId = route.params.id as string
const originUrl = computed(() => typeof window !== "undefined" ? window.location.origin : "")

const isCreateEndpointModalOpen = ref(false)
const endpointName = ref("")
const targetUrl = ref("")
const timeoutSeconds = ref(10)
const maxRetries = ref(3)
const retryBackoffSeconds = ref(5)
const isSubmitting = ref(false)
const createdSecretModalOpen = ref(false)
const createdSecret = ref("")
const createdPublicKey = ref("")

const loadData = async () => {
  if (workspaceStore.currentWorkspace) {
    await projectStore.fetchProject(workspaceStore.currentWorkspace.id, projectId)
    await endpointStore.fetchProjectEndpoints(workspaceStore.currentWorkspace.id, projectId)
  }
}

const handleCreateEndpoint = async () => {
  if (!workspaceStore.currentWorkspace || !endpointName.value || !targetUrl.value) return
  isSubmitting.value = true
  try {
    const ep = await endpointStore.createEndpoint(workspaceStore.currentWorkspace.id, projectId, {
      name: endpointName.value,
      target_url: targetUrl.value,
      timeout_seconds: timeoutSeconds.value,
      max_retries: maxRetries.value,
      retry_backoff_seconds: retryBackoffSeconds.value,
    })
    notificationStore.success("Эндпоинт успешно создан")
    isCreateEndpointModalOpen.value = false
    createdSecret.value = ep.secret || ""
    createdPublicKey.value = ep.public_key || ""
    createdSecretModalOpen.value = true

    endpointName.value = ""
    targetUrl.value = ""
  } catch (err: any) {
    notificationStore.error(err.response?.data?.error?.message || "Ошибка при создании эндпоинта")
  } finally {
    isSubmitting.value = false
  }
}

const handleDeleteProject = async () => {
  if (!confirm("Вы уверены, что хотите удалить этот проект?")) return
  if (!workspaceStore.currentWorkspace) return
  try {
    await projectStore.deleteProject(workspaceStore.currentWorkspace.id, projectId)
    notificationStore.success("Проект успешно удален")
    router.push("/projects")
  } catch (err: any) {
    notificationStore.error("Ошибка при удалении проекта")
  }
}

onMounted(() => {
  loadData()
})
</script>

<template>
  <div class="space-y-6">
    <Breadcrumbs
      :items="[
        { label: 'Проекты', to: '/projects' },
        { label: projectStore.currentProject?.name || 'Детали проекта' },
      ]"
    />

    <LoadingSpinner v-if="projectStore.isLoading && !projectStore.currentProject" text="Загрузка проекта..." />

    <div v-else-if="projectStore.currentProject" class="space-y-6">
      <!-- Project Header -->
      <div class="flex items-center justify-between flex-wrap gap-4 bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
        <div>
          <h1 class="text-xl font-bold text-slate-900 tracking-tight">
            {{ projectStore.currentProject.name }}
          </h1>
          <p class="text-xs text-slate-500 mt-1">
            {{ projectStore.currentProject.description || 'Описание отсутствует' }}
          </p>
        </div>

        <div class="flex items-center gap-3">
          <Button
            v-if="workspaceStore.isAdmin"
            variant="danger"
            @click="handleDeleteProject"
          >
            Удалить проект
          </Button>

          <Button
            v-if="workspaceStore.canEdit"
            variant="primary"
            @click="isCreateEndpointModalOpen = true"
          >
            <svg class="w-4 h-4 mr-1.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
            </svg>
            <span>Добавить эндпоинт</span>
          </Button>
        </div>
      </div>

      <!-- Endpoints in this project -->
      <Card title="Вебхук-эндпоинты проекта" :no-padding="true">
        <div v-if="endpointStore.endpoints.length > 0" class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead>
              <tr class="bg-slate-50/80 border-b border-slate-200 text-slate-500 font-semibold uppercase tracking-wider">
                <th class="py-3 px-4">Название</th>
                <th class="py-3 px-4">Публичный ключ</th>
                <th class="py-3 px-4">Целевой URL</th>
                <th class="py-3 px-4">Статус</th>
                <th class="py-3 px-4">Событий</th>
                <th class="py-3 px-4 text-right">Действия</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100">
              <tr
                v-for="ep in endpointStore.endpoints"
                :key="ep.id"
                class="hover:bg-slate-50 transition-colors"
              >
                <td class="py-3 px-4 font-bold text-slate-900">
                  {{ ep.name }}
                </td>
                <td class="py-3 px-4 font-mono text-slate-600 bg-slate-50 px-2 rounded max-w-[120px] truncate">
                  {{ ep.public_key }}
                </td>
                <td class="py-3 px-4 font-mono text-slate-500 max-w-xs truncate">
                  {{ ep.target_url }}
                </td>
                <td class="py-3 px-4">
                  <span
                    :class="[
                      'inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold border',
                      ep.is_active ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : 'bg-slate-100 text-slate-600 border-slate-200',
                    ]"
                  >
                    {{ ep.is_active ? 'Активен' : 'Отключен' }}
                  </span>
                </td>
                <td class="py-3 px-4 text-slate-700 font-medium">
                  {{ ep.events_count || 0 }}
                </td>
                <td class="py-3 px-4 text-right">
                  <RouterLink
                    :to="`/endpoints/${ep.id}`"
                    class="text-blue-600 hover:text-blue-800 font-medium"
                  >
                    Настроить →
                  </RouterLink>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <EmptyState
          v-else
          title="В этом проекте нет эндпоинтов"
          description="Добавьте эндпоинт, чтобы начать перенаправлять и мониторить вебхуки."
        >
          <template #action>
            <Button
              v-if="workspaceStore.canEdit"
              variant="primary"
              @click="isCreateEndpointModalOpen = true"
            >
              Добавить эндпоинт
            </Button>
          </template>
        </EmptyState>
      </Card>
    </div>

    <!-- Create Endpoint Modal -->
    <Modal v-model="isCreateEndpointModalOpen" title="Добавление нового вебхук-эндпоинта">
      <form class="space-y-4" @submit.prevent="handleCreateEndpoint">
        <div>
          <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
            Название эндпоинта
          </label>
          <input
            v-model="endpointName"
            type="text"
            required
            placeholder="Например: Stripe Payments Hook"
            class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
            Целевой URL назначения (Target URL)
          </label>
          <input
            v-model="targetUrl"
            type="url"
            required
            placeholder="https://api.mycompany.ru/webhooks"
            class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <p class="text-[11px] text-slate-400 mt-1">
            Куда PulseForge будет перенаправлять полученные события.
          </p>
        </div>

        <div class="grid grid-cols-3 gap-3">
          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
              Таймаут (сек)
            </label>
            <input
              v-model.number="timeoutSeconds"
              type="number"
              min="1"
              max="60"
              class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
              Повторы (Max)
            </label>
            <input
              v-model.number="maxRetries"
              type="number"
              min="0"
              max="10"
              class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
              Задержка (сек)
            </label>
            <input
              v-model.number="retryBackoffSeconds"
              type="number"
              min="1"
              max="300"
              class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>

        <div class="flex justify-end gap-2.5 pt-3">
          <Button variant="outline" type="button" @click="isCreateEndpointModalOpen = false">
            Отмена
          </Button>
          <Button variant="primary" type="submit" :loading="isSubmitting">
            Создать эндпоинт
          </Button>
        </div>
      </form>
    </Modal>

    <!-- Created Credentials Modal (shows Secret ONLY ONCE) -->
    <Modal v-model="createdSecretModalOpen" title="Эндпоинт успешно создан">
      <div class="space-y-4">
        <div class="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800">
          <strong>Внимание!</strong> Сохраните секретный ключ прямо сейчас. В целях безопасности он больше никогда не будет отображаться.
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
            Публичный URL для приема вебхуков:
          </label>
          <div class="p-2.5 bg-slate-100 rounded-lg font-mono text-xs text-slate-800 break-all select-all border border-slate-200">
            {{ `${originUrl}/api/v1/ingest/${createdPublicKey}` }}
          </div>
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
            Секретный ключ подписи (Secret):
          </label>
          <div class="p-2.5 bg-slate-900 text-emerald-400 rounded-lg font-mono text-xs break-all select-all">
            {{ createdSecret }}
          </div>
        </div>

        <div class="flex justify-end pt-2">
          <Button variant="primary" @click="createdSecretModalOpen = false">
            Я сохранил секрет
          </Button>
        </div>
      </div>
    </Modal>
  </div>
</template>
