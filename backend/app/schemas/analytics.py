import uuid
from typing import List, Optional
from app.schemas.common import APIModel


class MetricSummary(APIModel):
    total_events: int = 0
    successful_deliveries: int = 0
    failed_deliveries: int = 0
    success_rate: float = 0.0
    avg_response_time_ms: float = 0.0
    p95_response_time_ms: float = 0.0


class DailyChartPoint(APIModel):
    date: str
    total_events: int
    successful_deliveries: int
    failed_deliveries: int
    avg_latency_ms: float


class EndpointHealthItem(APIModel):
    id: uuid.UUID
    name: str
    project_id: uuid.UUID
    project_name: str
    target_url: str
    is_active: bool
    total_events_24h: int
    success_rate_24h: float
    avg_latency_ms_24h: float
    health_status: str  # Healthy, Degraded, Down
    last_event_at: Optional[str] = None


class RecentFailureItem(APIModel):
    event_id: uuid.UUID
    endpoint_id: uuid.UUID
    endpoint_name: str
    project_name: str
    received_at: str
    error_message: Optional[str] = None
    response_status: Optional[int] = None
    attempt_number: int


class AnalyticsOverview(APIModel):
    summary: MetricSummary
    daily_chart: List[DailyChartPoint]
    endpoint_health: List[EndpointHealthItem]
    recent_failures: List[RecentFailureItem]
