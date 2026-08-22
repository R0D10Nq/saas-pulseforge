<script setup lang="ts">
import { ref, onMounted, watch } from "vue"
import { useRouter } from "vue-router"
import { useWorkspaceStore } from "@/stores/workspace"
import { useProjectStore } from "@/stores/project"
import { useNotificationStore } from "@/stores/notification"
import Button from "@/components/common/Button.vue"
import Modal from "@/components/common/Modal.vue"
import LoadingSpinner from "@/components/common/LoadingSpinner.vue"
import EmptyState from "@/components/common/EmptyState.vue"

const router = useRouter()
const workspaceStore = useWorkspaceStore()
const projectStore = useProjectStore()
const notificationStore = useNotificationStore()

const isCreateModalOpen = ref(false)
const projectName = ref("")
const projectDescription = ref("")
const isSubmitting = ref(false)

const loadProjects = async () => {
  if (workspaceStore.currentWorkspace) {
    await projectStore.fetchProjects(workspaceStore.currentWorkspace.id)
  }
}

const handleCreateProject = async () => {
  if (!workspaceStore.currentWorkspace || !projectName.value) return
  isSubmitting.value = true
  try {
    await projectStore.createProject(workspaceStore.currentWorkspace.id, {
      name: projectName.value,
      description: projectDescription.value,
    })
    notificationStore.success("Проект успешно создан")
    isCreateModalOpen.value = false
    projectName.value = ""
    projectDescription.value = ""
  } catch (err: any) {
    notificationStore.error(err.response?.data?.error?.message || "Ошибка при создании проекта")
  } finally {
    isSubmitting.value = false
  }
}

watch(
  () => workspaceStore.currentWorkspace?.id,
  () => {
    loadProjects()
  }
)

onMounted(() => {
  loadProjects()
})
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between flex-wrap gap-4">
      <div>
        <h1 class="text-xl font-bold text-slate-900 tracking-tight">Проекты</h1>
        <p class="text-xs text-slate-500 mt-0.5">
          Группировка эндпоинтов по направлениям интеграций
        </p>
      </div>

      <Button
        v-if="workspaceStore.canEdit"
        variant="primary"
        @click="isCreateModalOpen = true"
      >
        <svg class="w-4 h-4 mr-1.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
        </svg>
        <span>Создать проект</span>
      </Button>
    </div>

    <!-- Loading State -->
    <LoadingSpinner v-if="projectStore.isLoading" text="Загрузка проектов..." />

    <!-- Projects Grid -->
    <div v-else-if="projectStore.projects.length > 0" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
      <div
        v-for="prj in projectStore.projects"
        :key="prj.id"
        class="bg-white rounded-xl border border-slate-200 p-5 shadow-sm hover:shadow-md transition-all cursor-pointer flex flex-col justify-between"
        @click="router.push(`/projects/${prj.id}`)"
      >
        <div class="space-y-2">
          <div class="flex items-center justify-between">
            <h3 class="text-base font-bold text-slate-900 leading-snug">{{ prj.name }}</h3>
            <span class="text-[11px] font-medium text-slate-400 bg-slate-100 px-2 py-0.5 rounded">
              {{ prj.endpoints_count || 0 }} эндпоинтов
            </span>
          </div>
          <p class="text-xs text-slate-500 line-clamp-2">
            {{ prj.description || 'Описание отсутствует' }}
          </p>
        </div>

        <div class="mt-5 pt-3 border-t border-slate-100 flex items-center justify-between text-xs text-slate-400 font-mono">
          <span>Срок хранения: {{ prj.retention_days }} дн.</span>
          <span class="text-blue-600 font-medium hover:underline">Открыть →</span>
        </div>
      </div>
    </div>

    <EmptyState
      v-else
      title="Проекты еще не созданы"
      description="Создайте первый проект, чтобы начать добавлять вебхук-эндпоинты."
    >
      <template #action>
        <Button
          v-if="workspaceStore.canEdit"
          variant="primary"
          @click="isCreateModalOpen = true"
        >
          Создать проект
        </Button>
      </template>
    </EmptyState>

    <!-- Create Project Modal -->
    <Modal v-model="isCreateModalOpen" title="Создание нового проекта">
      <form class="space-y-4" @submit.prevent="handleCreateProject">
        <div>
          <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
            Название проекта
          </label>
          <input
            v-model="projectName"
            type="text"
            required
            placeholder="Например: Платежи и заказы"
            class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
            Описание (опционально)
          </label>
          <textarea
            v-model="projectDescription"
            rows="3"
            placeholder="Краткое описание назначения проекта"
            class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          ></textarea>
        </div>

        <div class="flex justify-end gap-2.5 pt-2">
          <Button variant="outline" type="button" @click="isCreateModalOpen = false">
            Отмена
          </Button>
          <Button variant="primary" type="submit" :loading="isSubmitting">
            Создать
          </Button>
        </div>
      </form>
    </Modal>
  </div>
</template>
