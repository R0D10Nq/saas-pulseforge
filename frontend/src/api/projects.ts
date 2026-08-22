import { apiClient } from "./client"
import { Project } from "@/types"

export const projectsApi = {
  async list(workspaceId: string): Promise<Project[]> {
    const { data } = await apiClient.get<Project[]>(`/workspaces/${workspaceId}/projects`)
    return data
  },

  async get(workspaceId: string, projectId: string): Promise<Project> {
    const { data } = await apiClient.get<Project>(`/workspaces/${workspaceId}/projects/${projectId}`)
    return data
  },

  async create(
    workspaceId: string,
    payload: { name: string; slug?: string; description?: string; retention_days?: number }
  ): Promise<Project> {
    const { data } = await apiClient.post<Project>(`/workspaces/${workspaceId}/projects`, payload)
    return data
  },

  async update(
    workspaceId: string,
    projectId: string,
    payload: { name?: string; description?: string; is_active?: boolean; retention_days?: number }
  ): Promise<Project> {
    const { data } = await apiClient.put<Project>(`/workspaces/${workspaceId}/projects/${projectId}`, payload)
    return data
  },

  async delete(workspaceId: string, projectId: string): Promise<void> {
    await apiClient.delete(`/workspaces/${workspaceId}/projects/${projectId}`)
  },
}
