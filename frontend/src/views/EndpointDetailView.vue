<script setup lang="ts">
import { ref, computed, onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import { useWorkspaceStore } from "@/stores/workspace"
import { useEndpointStore } from "@/stores/endpoint"
import { useNotificationStore } from "@/stores/notification"
import Card from "@/components/common/Card.vue"
import Button from "@/components/common/Button.vue"
import Badge from "@/components/common/Badge.vue"
import Breadcrumbs from "@/components/layout/Breadcrumbs.vue"
import LoadingSpinner from "@/components/common/LoadingSpinner.vue"

const route = useRoute()
const router = useRouter()
const workspaceStore = useWorkspaceStore()
const endpointStore = useEndpointStore()
const notificationStore = useNotificationStore()

const endpointId = route.params.id as string
const originUrl = computed(() => typeof window !== "undefined" ? window.location.origin : "")

const endpoint = ref<any>(null)
const name = ref("")
const targetUrl = ref("")
const timeoutSeconds = ref(10)
const maxRetries = ref(3)
const retryBackoffSeconds = ref(5)
const isActive = ref(true)
const isSaving = ref(false)

const loadEndpoint = async () => {
  if (workspaceStore.currentWorkspace) {
    const list = await endpointStore.fetchAllWorkspaceEndpoints(workspaceStore.currentWorkspace.id)
    const found = list.find((e) => e.id === endpointId)
    if (found) {
      endpoint.value = found
      name.value = found.name
      targetUrl.value = found.target_url
      timeoutSeconds.value = found.timeout_seconds
      maxRetries.value = found.max_retries
      retryBackoffSeconds.value = found.retry_backoff_seconds
      isActive.value = found.is_active
    }
  }
}

const handleSave = async () => {
  if (!workspaceStore.currentWorkspace || !endpoint.value) return
  isSaving.value = true
  try {
    const updated = await endpointStore.updateEndpoint(
      workspaceStore.currentWorkspace.id,
      endpoint.value.project_id,
      endpointId,
      {
        name: name.value,
        target_url: targetUrl.value,
        timeout_seconds: timeoutSeconds.value,
        max_retries: maxRetries.value,
        retry_backoff_seconds: retryBackoffSeconds.value,
        is_active: isActive.value,
      }
    )
    endpoint.value = updated
    notificationStore.success("Настройки эндпоинта успешно сохранены")
  } catch (err: any) {
    notificationStore.error(err.response?.data?.error?.message || "Ошибка сохранения настроек")
  } finally {
    isSaving.value = false
  }
}

const handleDelete = async () => {
  if (!confirm("Вы уверены, что хотите удалить этот эндпоинт?")) return
  if (!workspaceStore.currentWorkspace || !endpoint.value) return
  try {
    await endpointStore.deleteEndpoint(
      workspaceStore.currentWorkspace.id,
      endpoint.value.project_id,
      endpointId
    )
    notificationStore.success("Эндпоинт успешно удален")
    router.push("/endpoints")
  } catch (err: any) {
    notificationStore.error("Ошибка при удалении эндпоинта")
  }
}

const copyIngestUrl = async () => {
  if (!endpoint.value) return
  const url = `${window.location.origin}/api/v1/ingest/${endpoint.value.public_key}`
  try {
    await navigator.clipboard.writeText(url)
    notificationStore.success("URL скопирован в буфер обмена")
  } catch {
    notificationStore.error("Не удалось скопировать URL")
  }
}

onMounted(() => {
  loadEndpoint()
})
</script>

<template>
  <div class="space-y-6">
    <Breadcrumbs
      :items="[
        { label: 'Эндпоинты', to: '/endpoints' },
        { label: endpoint?.name || 'Настройка эндпоинта' },
      ]"
    />

    <LoadingSpinner v-if="!endpoint" text="Загрузка настроек..." />

    <div v-else class="space-y-6">
      <!-- Header -->
      <div class="flex items-center justify-between flex-wrap gap-4 bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
        <div>
          <div class="flex items-center gap-3">
            <h1 class="text-xl font-bold text-slate-900 tracking-tight">{{ endpoint.name }}</h1>
            <Badge :status="endpoint.is_active ? 'ACTIVE' : 'DISABLED'">
              {{ endpoint.is_active ? 'Активен' : 'Отключен' }}
            </Badge>
          </div>
          <p class="text-xs text-slate-500 mt-1 font-mono">
            Ключ: {{ endpoint.public_key }}
          </p>
        </div>

        <div class="flex items-center gap-3">
          <Button
            v-if="workspaceStore.isAdmin"
            variant="danger"
            @click="handleDelete"
          >
            Удалить
          </Button>
          <Button
            v-if="workspaceStore.canEdit"
            variant="primary"
            :loading="isSaving"
            @click="handleSave"
          >
            Сохранить изменения
          </Button>
        </div>
      </div>

      <!-- Ingest URL Box -->
      <Card title="Точка приема вебхуков (Ingest URL)">
        <div class="space-y-2">
          <p class="text-xs text-slate-500">
            Укажите данный URL в настройках стороннего сервиса (Stripe, GitHub, CRM и др.):
          </p>
          <div class="flex items-center gap-2">
            <input
              type="text"
              readonly
              :value="`${originUrl}/api/v1/ingest/${endpoint.public_key}`"
              class="w-full px-3.5 py-2 rounded-lg bg-slate-50 border border-slate-300 font-mono text-xs text-slate-800 select-all"
            />
            <Button variant="outline" @click="copyIngestUrl">
              Копировать
            </Button>
          </div>
        </div>
      </Card>

      <!-- Settings Form -->
      <Card title="Параметры доставки">
        <form class="space-y-5" @submit.prevent="handleSave">
          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
              Название эндпоинта
            </label>
            <input
              v-model="name"
              type="text"
              required
              class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
              Целевой URL (Target URL)
            </label>
            <input
              v-model="targetUrl"
              type="url"
              required
              class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <p class="text-[11px] text-slate-400 mt-1">
              Адрес вашего внутреннего обработчика, куда PulseForge доставляет валидированные события.
            </p>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
                HTTP Таймаут (секунд)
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
                Максимум повторов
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
                Интервал повтора (секунд)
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

          <div class="pt-2">
            <label class="flex items-center gap-2.5 cursor-pointer">
              <input
                v-model="isActive"
                type="checkbox"
                class="w-4 h-4 rounded text-blue-600 focus:ring-blue-500 border-slate-300"
              />
              <span class="text-xs font-medium text-slate-700">Эндпоинт активен и принимает события</span>
            </label>
          </div>
        </form>
      </Card>
    </div>
  </div>
</template>
