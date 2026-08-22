import { defineStore } from "pinia"
import { ref } from "vue"
import { endpointsApi } from "@/api/endpoints"
import { Endpoint } from "@/types"

export const useEndpointStore = defineStore("endpoint", () => {
  const endpoints = ref<Endpoint[]>([])
  const currentEndpoint = ref<Endpoint | null>(null)
  const newlyCreatedSecret = ref<string | null>(null)
  const isLoading = ref(false)

  const fetchAllWorkspaceEndpoints = async (workspaceId: string) => {
    isLoading.value = true
    try {
      const data = await endpointsApi.listAll(workspaceId)
      endpoints.value = data
      return data
    } finally {
      isLoading.value = false
    }
  }

  const fetchProjectEndpoints = async (workspaceId: string, projectId: string) => {
    isLoading.value = true
    try {
      const data = await endpointsApi.list(workspaceId, projectId)
      endpoints.value = data
      return data
    } finally {
      isLoading.value = false
    }
  }

  const fetchEndpoint = async (workspaceId: string, projectId: string, endpointId: string) => {
    isLoading.value = true
    try {
      const data = await endpointsApi.get(workspaceId, projectId, endpointId)
      currentEndpoint.value = data
      return data
    } finally {
      isLoading.value = false
    }
  }

  const createEndpoint = async (
    workspaceId: string,
    projectId: string,
    payload: {
      name: string
      target_url: string
      is_active?: boolean
      timeout_seconds?: number
      max_retries?: number
      retry_backoff_seconds?: number
    }
  ) => {
    const ep = await endpointsApi.create(workspaceId, projectId, payload)
    newlyCreatedSecret.value = ep.secret || null
    await fetchAllWorkspaceEndpoints(workspaceId)
    return ep
  }

  const updateEndpoint = async (
    workspaceId: string,
    projectId: string,
    endpointId: string,
    payload: {
      name?: string
      target_url?: string
      is_active?: boolean
      timeout_seconds?: number
      max_retries?: number
      retry_backoff_seconds?: number
    }
  ) => {
    const updated = await endpointsApi.update(workspaceId, projectId, endpointId, payload)
    await fetchAllWorkspaceEndpoints(workspaceId)
    if (currentEndpoint.value?.id === endpointId) {
      currentEndpoint.value = updated
    }
    return updated
  }

  const deleteEndpoint = async (workspaceId: string, projectId: string, endpointId: string) => {
    await endpointsApi.delete(workspaceId, projectId, endpointId)
    await fetchAllWorkspaceEndpoints(workspaceId)
  }

  return {
    endpoints,
    currentEndpoint,
    newlyCreatedSecret,
    isLoading,
    fetchAllWorkspaceEndpoints,
    fetchProjectEndpoints,
    fetchEndpoint,
    createEndpoint,
    updateEndpoint,
    deleteEndpoint,
  }
})
