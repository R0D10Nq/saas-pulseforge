export type WorkspaceRole = "OWNER" | "ADMIN" | "MEMBER" | "VIEWER"

export type EventStatus = "RECEIVED" | "PROCESSING" | "DELIVERED" | "FAILED" | "PARTIAL_FAILURE"

export type DeliveryStatus = "PENDING" | "SUCCESS" | "FAILED" | "RETRYING"

export type HealthStatus = "Healthy" | "Degraded" | "Down"

export interface User {
  id: string
  email: string
  first_name: string
  last_name: string
  is_active: boolean
  created_at: string
  last_login_at?: string | null
}

export interface Workspace {
  id: string
  name: string
  slug: string
  retention_days: number
  created_at: string
  updated_at: string
  role?: WorkspaceRole
  members_count?: number
  projects_count?: number
}

export interface WorkspaceMember {
  id: string
  workspace_id: string
  user_id: string
  role: WorkspaceRole
  created_at: string
  user: User
}

export interface Project {
  id: string
  workspace_id: string
  name: string
  slug: string
  description?: string | null
  is_active: boolean
  retention_days: number
  created_at: string
  updated_at: string
  endpoints_count?: number
}

export interface Endpoint {
  id: string
  project_id: string
  name: string
  public_key: string
  target_url: string
  secret?: string
  is_active: boolean
  timeout_seconds: number
  max_retries: number
  retry_backoff_seconds: number
  created_at: string
  updated_at: string
  last_event_at?: string | null
  events_count?: number
  success_rate?: number
  health_status?: HealthStatus
  project_name?: string | null
}

export interface Delivery {
  id: string
  event_id: string
  attempt_number: number
  status: DeliveryStatus
  started_at: string
  finished_at?: string | null
  duration_ms?: number | null
  response_status?: number | null
  response_headers?: Record<string, any> | null
  response_body?: string | null
  error_message?: string | null
  is_manual_replay: boolean
}

export interface EventItem {
  id: string
  endpoint_id: string
  external_event_id?: string | null
  event_type: string
  request_method: string
  content_type?: string | null
  source_ip?: string | null
  received_at: string
  status: EventStatus
  deliveries_count?: number
  last_delivery_status?: string | null
  last_duration_ms?: number | null
  endpoint_name?: string | null
  project_id?: string | null
  project_name?: string | null
}

export interface EventDetail extends EventItem {
  headers: Record<string, any>
  payload?: any
  raw_body?: string | null
  deliveries: Delivery[]
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface MetricSummary {
  total_events: number
  successful_deliveries: number
  failed_deliveries: number
  success_rate: number
  avg_response_time_ms: number
  p95_response_time_ms: number
}

export interface DailyChartPoint {
  date: string
  total_events: number
  successful_deliveries: number
  failed_deliveries: number
  avg_latency_ms: number
}

export interface EndpointHealthItem {
  id: string
  name: string
  project_id: string
  project_name: string
  target_url: string
  is_active: boolean
  total_events_24h: number
  success_rate_24h: number
  avg_latency_ms_24h: number
  health_status: HealthStatus
  last_event_at?: string | null
}

export interface RecentFailureItem {
  event_id: string
  endpoint_id: string
  endpoint_name: string
  project_name: string
  received_at: string
  error_message?: string | null
  response_status?: number | null
  attempt_number: number
}

export interface AnalyticsOverview {
  summary: MetricSummary
  daily_chart: DailyChartPoint[]
  endpoint_health: EndpointHealthItem[]
  recent_failures: RecentFailureItem[]
}

export interface AuditLog {
  id: string
  workspace_id: string
  user_id?: string | null
  user_email?: string | null
  action: string
  entity_type: string
  entity_id?: string | null
  metadata_json?: Record<string, any> | null
  ip_address?: string | null
  created_at: string
}
