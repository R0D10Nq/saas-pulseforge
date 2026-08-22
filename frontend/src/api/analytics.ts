import { apiClient } from "./client"
import { AnalyticsOverview } from "@/types"

export const analyticsApi = {
  async getOverview(
    workspaceId: string,
    params: { days?: number; project_id?: string; endpoint_id?: string } = {}
  ): Promise<AnalyticsOverview> {
    const { data } = await apiClient.get<AnalyticsOverview>(
      `/workspaces/${workspaceId}/analytics/overview`,
      { params }
    )
    return data
  },
}
