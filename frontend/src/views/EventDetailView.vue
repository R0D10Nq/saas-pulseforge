<script setup lang="ts">
import { onMounted } from "vue"
import { useRoute } from "vue-router"
import { useWorkspaceStore } from "@/stores/workspace"
import { useEventStore } from "@/stores/event"
import { useNotificationStore } from "@/stores/notification"
import Card from "@/components/common/Card.vue"
import Badge from "@/components/common/Badge.vue"
import Button from "@/components/common/Button.vue"
import Breadcrumbs from "@/components/layout/Breadcrumbs.vue"
import EventPayloadViewer from "@/components/events/EventPayloadViewer.vue"
import EventTimeline from "@/components/events/EventTimeline.vue"
import LoadingSpinner from "@/components/common/LoadingSpinner.vue"

const route = useRoute()
const workspaceStore = useWorkspaceStore()
const eventStore = useEventStore()
const notificationStore = useNotificationStore()

const eventId = route.params.id as string

const loadEvent = async () => {
  if (workspaceStore.currentWorkspace) {
    await eventStore.fetchEvent(workspaceStore.currentWorkspace.id, eventId)
  }
}

const handleReplay = async () => {
  if (!workspaceStore.currentWorkspace || !eventStore.currentEvent) return
  try {
    await eventStore.replayEvent(workspaceStore.currentWorkspace.id, eventId)
    notificationStore.success("Повторная доставка успешно запущена")
  } catch (err: any) {
    notificationStore.error(err.response?.data?.error?.message || "Ошибка при повторной отправке")
  }
}

onMounted(async () => {
  await loadEvent()
})

const formatTime = (ts: string) => {
  try {
    const d = new Date(ts)
    return d.toLocaleString("ru-RU")
  } catch {
    return ts
  }
}
</script>

<template>
  <div class="space-y-6">
    <Breadcrumbs
      :items="[
        { label: 'События', to: '/events' },
        { label: eventStore.currentEvent?.event_type || 'Детали события' },
      ]"
    />

    <LoadingSpinner v-if="eventStore.isLoading && !eventStore.currentEvent" text="Загрузка деталей события..." />

    <div v-else-if="eventStore.currentEvent" class="space-y-6">
      <!-- Header with Status & Replay Button -->
      <div class="flex items-center justify-between flex-wrap gap-4 bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
        <div class="space-y-1">
          <div class="flex items-center gap-3">
            <h1 class="text-xl font-bold text-slate-900 font-mono tracking-tight">
              {{ eventStore.currentEvent.event_type }}
            </h1>
            <Badge :status="eventStore.currentEvent.status" />
          </div>
          <p class="text-xs text-slate-400 font-mono">
            ID: {{ eventStore.currentEvent.id }}
          </p>
        </div>

        <div class="flex items-center gap-3">
          <Button
            v-if="workspaceStore.canEdit"
            variant="primary"
            :loading="eventStore.isReplaying"
            @click="handleReplay"
          >
            <svg class="w-4 h-4 mr-1.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            <span>Повторить отправку (Replay)</span>
          </Button>
        </div>
      </div>

      <!-- Main Two-Column Layout -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <!-- Left 2 Cols: Payload & Headers -->
        <div class="lg:col-span-2 space-y-6">
          <Card title="Содержимое запроса" subtitle="Данные, полученные в вебхуке">
            <EventPayloadViewer
              :payload="eventStore.currentEvent.payload"
              :raw-body="eventStore.currentEvent.raw_body"
              :headers="eventStore.currentEvent.headers"
            />
          </Card>
        </div>

        <!-- Right 1 Col: Overview & Deliveries Timeline -->
        <div class="space-y-6">
          <!-- Overview Card -->
          <Card title="Сведения о событии">
            <dl class="divide-y divide-slate-100 text-xs">
              <div class="py-2.5 flex justify-between">
                <dt class="text-slate-500 font-medium">Эндпоинт</dt>
                <dd class="text-slate-900 font-semibold">{{ eventStore.currentEvent.endpoint_name }}</dd>
              </div>
              <div class="py-2.5 flex justify-between">
                <dt class="text-slate-500 font-medium">Проект</dt>
                <dd class="text-slate-900 font-semibold">{{ eventStore.currentEvent.project_name }}</dd>
              </div>
              <div class="py-2.5 flex justify-between">
                <dt class="text-slate-500 font-medium">Время получения</dt>
                <dd class="text-slate-700 font-mono">{{ formatTime(eventStore.currentEvent.received_at) }}</dd>
              </div>
              <div class="py-2.5 flex justify-between">
                <dt class="text-slate-500 font-medium">HTTP Метод</dt>
                <dd class="font-mono font-bold text-slate-800">{{ eventStore.currentEvent.request_method }}</dd>
              </div>
              <div class="py-2.5 flex justify-between">
                <dt class="text-slate-500 font-medium">IP Источника</dt>
                <dd class="text-slate-700 font-mono">{{ eventStore.currentEvent.source_ip || '—' }}</dd>
              </div>
              <div v-if="eventStore.currentEvent.external_event_id" class="py-2.5 flex justify-between">
                <dt class="text-slate-500 font-medium">X-Event-ID</dt>
                <dd class="text-slate-700 font-mono truncate max-w-[150px]">{{ eventStore.currentEvent.external_event_id }}</dd>
              </div>
            </dl>
          </Card>

          <!-- Deliveries History Timeline Card -->
          <Card title="История доставок" subtitle="Попытки отправки на целевой сервер">
            <EventTimeline :deliveries="eventStore.currentEvent.deliveries" />
          </Card>
        </div>
      </div>
    </div>
  </div>
</template>
