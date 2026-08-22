import { apiClient } from "./client"
import { AuditLog } from "@/types"

export const auditApi = {
  async list(workspaceId: string, limit = 50, offset = 0): Promise<AuditLog[]> {
    const { data } = await apiClient.get<AuditLog[]>(
      `/workspaces/${workspaceId}/audit-logs`,
      { params: { limit, offset } }
    )
    return data
  },
}
