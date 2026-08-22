import { apiClient } from "./client"
import { Workspace, WorkspaceMember, WorkspaceRole } from "@/types"

export const workspacesApi = {
  async list(): Promise<Workspace[]> {
    const { data } = await apiClient.get<Workspace[]>("/workspaces")
    return data
  },

  async get(workspaceId: string): Promise<Workspace> {
    const { data } = await apiClient.get<Workspace>(`/workspaces/${workspaceId}`)
    return data
  },

  async create(payload: { name: string; slug?: string }): Promise<Workspace> {
    const { data } = await apiClient.post<Workspace>("/workspaces", payload)
    return data
  },

  async update(workspaceId: string, payload: { name?: string; retention_days?: number }): Promise<Workspace> {
    const { data } = await apiClient.put<Workspace>(`/workspaces/${workspaceId}`, payload)
    return data
  },

  async delete(workspaceId: string): Promise<void> {
    await apiClient.delete(`/workspaces/${workspaceId}`)
  },

  async listMembers(workspaceId: string): Promise<WorkspaceMember[]> {
    const { data } = await apiClient.get<WorkspaceMember[]>(`/workspaces/${workspaceId}/members`)
    return data
  },

  async addMember(workspaceId: string, payload: { email: string; role: WorkspaceRole }): Promise<WorkspaceMember> {
    const { data } = await apiClient.post<WorkspaceMember>(`/workspaces/${workspaceId}/members`, payload)
    return data
  },

  async updateMemberRole(workspaceId: string, userId: string, role: WorkspaceRole): Promise<WorkspaceMember> {
    const { data } = await apiClient.put<WorkspaceMember>(`/workspaces/${workspaceId}/members/${userId}`, { role })
    return data
  },

  async removeMember(workspaceId: string, userId: string): Promise<void> {
    await apiClient.delete(`/workspaces/${workspaceId}/members/${userId}`)
  },
}
