import { apiClient } from "./client"
import { Delivery, EventDetail, EventItem, PaginatedResponse } from "@/types"

export interface EventFilterQuery {
  page?: number
  page_size?: number
  status?: string
  endpoint_id?: string
  project_id?: string
  event_type?: string
  date_from?: string
  date_to?: string
  search?: string
}

export const eventsApi = {
  async list(workspaceId: string, params: EventFilterQuery = {}): Promise<PaginatedResponse<EventItem>> {
    const { data } = await apiClient.get<PaginatedResponse<EventItem>>(
      `/workspaces/${workspaceId}/events`,
      { params }
    )
    return data
  },

  async get(workspaceId: string, eventId: string): Promise<EventDetail> {
    const { data } = await apiClient.get<EventDetail>(`/workspaces/${workspaceId}/events/${eventId}`)
    return data
  },

  async replay(workspaceId: string, eventId: string): Promise<Delivery> {
    const { data } = await apiClient.post<Delivery>(
      `/workspaces/${workspaceId}/events/${eventId}/replay`
    )
    return data
  },
}
