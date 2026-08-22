import { apiClient } from "./client"
import { Endpoint } from "@/types"

export const endpointsApi = {
  async listAll(workspaceId: string): Promise<Endpoint[]> {
    const { data } = await apiClient.get<Endpoint[]>(`/workspaces/${workspaceId}/endpoints`)
    return data
  },

  async list(workspaceId: string, projectId: string): Promise<Endpoint[]> {
    const { data } = await apiClient.get<Endpoint[]>(
      `/workspaces/${workspaceId}/projects/${projectId}/endpoints`
    )
    return data
  },

  async get(workspaceId: string, projectId: string, endpointId: string): Promise<Endpoint> {
    const { data } = await apiClient.get<Endpoint>(
      `/workspaces/${workspaceId}/projects/${projectId}/endpoints/${endpointId}`
    )
    return data
  },

  async create(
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
  ): Promise<Endpoint> {
    const { data } = await apiClient.post<Endpoint>(
      `/workspaces/${workspaceId}/projects/${projectId}/endpoints`,
      payload
    )
    return data
  },

  async update(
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
  ): Promise<Endpoint> {
    const { data } = await apiClient.put<Endpoint>(
      `/workspaces/${workspaceId}/projects/${projectId}/endpoints/${endpointId}`,
      payload
    )
    return data
  },

  async delete(workspaceId: string, projectId: string, endpointId: string): Promise<void> {
    await apiClient.delete(
      `/workspaces/${workspaceId}/projects/${projectId}/endpoints/${endpointId}`
    )
  },
}
