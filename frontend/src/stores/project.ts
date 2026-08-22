import { defineStore } from "pinia"
import { ref } from "vue"
import { projectsApi } from "@/api/projects"
import { Project } from "@/types"

export const useProjectStore = defineStore("project", () => {
  const projects = ref<Project[]>([])
  const currentProject = ref<Project | null>(null)
  const isLoading = ref(false)

  const fetchProjects = async (workspaceId: string) => {
    isLoading.value = true
    try {
      const data = await projectsApi.list(workspaceId)
      projects.value = data
      return data
    } finally {
      isLoading.value = false
    }
  }

  const fetchProject = async (workspaceId: string, projectId: string) => {
    isLoading.value = true
    try {
      const data = await projectsApi.get(workspaceId, projectId)
      currentProject.value = data
      return data
    } finally {
      isLoading.value = false
    }
  }

  const createProject = async (
    workspaceId: string,
    payload: { name: string; slug?: string; description?: string; retention_days?: number }
  ) => {
    const prj = await projectsApi.create(workspaceId, payload)
    await fetchProjects(workspaceId)
    return prj
  }

  const updateProject = async (
    workspaceId: string,
    projectId: string,
    payload: { name?: string; description?: string; is_active?: boolean; retention_days?: number }
  ) => {
    const updated = await projectsApi.update(workspaceId, projectId, payload)
    await fetchProjects(workspaceId)
    if (currentProject.value?.id === projectId) {
      currentProject.value = updated
    }
    return updated
  }

  const deleteProject = async (workspaceId: string, projectId: string) => {
    await projectsApi.delete(workspaceId, projectId)
    await fetchProjects(workspaceId)
  }

  return {
    projects,
    currentProject,
    isLoading,
    fetchProjects,
    fetchProject,
    createProject,
    updateProject,
    deleteProject,
  }
})
