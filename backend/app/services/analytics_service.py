import math
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery import Delivery, DeliveryStatus
from app.models.endpoint import Endpoint
from app.models.event import Event, EventStatus
from app.models.project import Project
from app.schemas.analytics import (
    AnalyticsOverview,
    DailyChartPoint,
    EndpointHealthItem,
    MetricSummary,
    RecentFailureItem,
)
from app.services.endpoint_service import EndpointService


class AnalyticsService:
    @staticmethod
    async def get_overview(
        db: AsyncSession,
        workspace_id: uuid.UUID,
        days: int = 7,
        project_id: Optional[uuid.UUID] = None,
        endpoint_id: Optional[uuid.UUID] = None,
    ) -> AnalyticsOverview:
        """Расчет сводной аналитики и метрик для рабочего пространства."""
        now = datetime.now(timezone.utc)
        since_date = now - timedelta(days=days)
        since_24h = now - timedelta(hours=24)

        # Базовые условия для событий пространства
        event_base = (
            select(Event.id)
            .join(Endpoint, Endpoint.id == Event.endpoint_id)
            .join(Project, Project.id == Endpoint.project_id)
            .where(
                Project.workspace_id == workspace_id,
                Project.is_deleted.is_(False),
                Endpoint.is_deleted.is_(False),
                Event.received_at >= since_date,
            )
        )
        if project_id:
            event_base = event_base.where(Project.id == project_id)
        if endpoint_id:
            event_base = event_base.where(Endpoint.id == endpoint_id)

        # 1. Total events
        total_stmt = select(func.count()).select_from(event_base.subquery())
        total_events = (await db.execute(total_stmt)).scalar() or 0

        # 2. Deliveries stats
        deliv_base = (
            select(Delivery)
            .join(Event, Event.id == Delivery.event_id)
            .join(Endpoint, Endpoint.id == Event.endpoint_id)
            .join(Project, Project.id == Endpoint.project_id)
            .where(
                Project.workspace_id == workspace_id,
                Project.is_deleted.is_(False),
                Endpoint.is_deleted.is_(False),
                Delivery.started_at >= since_date,
            )
        )
        if project_id:
            deliv_base = deliv_base.where(Project.id == project_id)
        if endpoint_id:
            deliv_base = deliv_base.where(Endpoint.id == endpoint_id)

        # Counts by status
        succ_stmt = select(func.count()).select_from(
            deliv_base.where(Delivery.status == DeliveryStatus.SUCCESS).subquery()
        )
        succ_count = (await db.execute(succ_stmt)).scalar() or 0

        fail_stmt = select(func.count()).select_from(
            deliv_base.where(Delivery.status == DeliveryStatus.FAILED).subquery()
        )
        fail_count = (await db.execute(fail_stmt)).scalar() or 0

        total_deliveries = succ_count + fail_count
        success_rate = (succ_count / total_deliveries * 100.0) if total_deliveries > 0 else 100.0

        # Avg and P95 latency calculation
        latencies_stmt = (
            select(Delivery.duration_ms)
            .join(Event, Event.id == Delivery.event_id)
            .join(Endpoint, Endpoint.id == Event.endpoint_id)
            .join(Project, Project.id == Endpoint.project_id)
            .where(
                Project.workspace_id == workspace_id,
                Delivery.duration_ms.is_not(None),
                Delivery.started_at >= since_date,
            )
            .order_by(Delivery.duration_ms.asc())
        )
        latencies_res = await db.execute(latencies_stmt)
        latencies = [row[0] for row in latencies_res.all() if row[0] is not None]

        avg_latency = (sum(latencies) / len(latencies)) if latencies else 0.0
        p95_latency = 0.0
        if latencies:
            p95_idx = int(math.ceil(0.95 * len(latencies))) - 1
            p95_latency = float(latencies[max(0, min(p95_idx, len(latencies) - 1))])

        summary = MetricSummary(
            total_events=total_events,
            successful_deliveries=succ_count,
            failed_deliveries=fail_count,
            success_rate=round(success_rate, 1),
            avg_response_time_ms=round(avg_latency, 1),
            p95_response_time_ms=round(p95_latency, 1),
        )

        # 3. Daily chart points
        daily_points = []
        for i in range(days - 1, -1, -1):
            day_date = (now - timedelta(days=i)).date()
            day_start = datetime.combine(day_date, datetime.min.time(), tzinfo=timezone.utc)
            day_end = datetime.combine(day_date, datetime.max.time(), tzinfo=timezone.utc)

            # Events on day
            d_ev_stmt = (
                select(func.count(Event.id))
                .join(Endpoint, Endpoint.id == Event.endpoint_id)
                .join(Project, Project.id == Endpoint.project_id)
                .where(
                    Project.workspace_id == workspace_id,
                    Event.received_at >= day_start,
                    Event.received_at <= day_end,
                )
            )
            d_events = (await db.execute(d_ev_stmt)).scalar() or 0

            # Deliveries on day
            d_succ_stmt = (
                select(func.count(Delivery.id))
                .join(Event, Event.id == Delivery.event_id)
                .join(Endpoint, Endpoint.id == Event.endpoint_id)
                .join(Project, Project.id == Endpoint.project_id)
                .where(
                    Project.workspace_id == workspace_id,
                    Delivery.status == DeliveryStatus.SUCCESS,
                    Delivery.started_at >= day_start,
                    Delivery.started_at <= day_end,
                )
            )
            d_succ = (await db.execute(d_succ_stmt)).scalar() or 0

            d_fail_stmt = (
                select(func.count(Delivery.id))
                .join(Event, Event.id == Delivery.event_id)
                .join(Endpoint, Endpoint.id == Event.endpoint_id)
                .join(Project, Project.id == Endpoint.project_id)
                .where(
                    Project.workspace_id == workspace_id,
                    Delivery.status == DeliveryStatus.FAILED,
                    Delivery.started_at >= day_start,
                    Delivery.started_at <= day_end,
                )
            )
            d_fail = (await db.execute(d_fail_stmt)).scalar() or 0

            d_lat_stmt = (
                select(func.avg(Delivery.duration_ms))
                .join(Event, Event.id == Delivery.event_id)
                .join(Endpoint, Endpoint.id == Event.endpoint_id)
                .join(Project, Project.id == Endpoint.project_id)
                .where(
                    Project.workspace_id == workspace_id,
                    Delivery.duration_ms.is_not(None),
                    Delivery.started_at >= day_start,
                    Delivery.started_at <= day_end,
                )
            )
            d_avg_lat = (await db.execute(d_lat_stmt)).scalar() or 0.0

            daily_points.append(
                DailyChartPoint(
                    date=day_date.isoformat(),
                    total_events=d_events,
                    successful_deliveries=d_succ,
                    failed_deliveries=d_fail,
                    avg_latency_ms=round(float(d_avg_lat), 1),
                )
            )

        # 4. Endpoint health items (calculated for 24h)
        ep_stmt = (
            select(Endpoint, Project.name.label("project_name"))
            .join(Project, Project.id == Endpoint.project_id)
            .where(
                Project.workspace_id == workspace_id,
                Project.is_deleted.is_(False),
                Endpoint.is_deleted.is_(False),
            )
            .order_by(Endpoint.name.asc())
        )
        ep_rows = (await db.execute(ep_stmt)).all()

        endpoint_health_items = []
        for ep, prj_name in ep_rows:
            # 24h stats
            e_24_stmt = select(func.count(Event.id)).where(
                Event.endpoint_id == ep.id,
                Event.received_at >= since_24h,
            )
            e_24_total = (await db.execute(e_24_stmt)).scalar() or 0

            s_24_stmt = (
                select(func.count(Delivery.id))
                .join(Event, Event.id == Delivery.event_id)
                .where(
                    Event.endpoint_id == ep.id,
                    Delivery.status == DeliveryStatus.SUCCESS,
                    Delivery.started_at >= since_24h,
                )
            )
            s_24_succ = (await db.execute(s_24_stmt)).scalar() or 0

            l_24_stmt = (
                select(func.avg(Delivery.duration_ms))
                .join(Event, Event.id == Delivery.event_id)
                .where(
                    Event.endpoint_id == ep.id,
                    Delivery.duration_ms.is_not(None),
                    Delivery.started_at >= since_24h,
                )
            )
            l_24_avg = (await db.execute(l_24_stmt)).scalar() or 0.0

            ep_succ_rate = (s_24_succ / e_24_total * 100.0) if e_24_total > 0 else 100.0
            status_health = EndpointService.calculate_health_status(e_24_total, ep_succ_rate)

            endpoint_health_items.append(
                EndpointHealthItem(
                    id=ep.id,
                    name=ep.name,
                    project_id=ep.project_id,
                    project_name=prj_name,
                    target_url=ep.target_url,
                    is_active=ep.is_active,
                    total_events_24h=e_24_total,
                    success_rate_24h=round(ep_succ_rate, 1),
                    avg_latency_ms_24h=round(float(l_24_avg), 1),
                    health_status=status_health,
                    last_event_at=ep.last_event_at.isoformat() if ep.last_event_at else None,
                )
            )

        # 5. Recent failures
        fail_events_stmt = (
            select(
                Event.id.label("event_id"),
                Endpoint.id.label("endpoint_id"),
                Endpoint.name.label("endpoint_name"),
                Project.name.label("project_name"),
                Event.received_at,
                Delivery.error_message,
                Delivery.response_status,
                Delivery.attempt_number,
            )
            .join(Endpoint, Endpoint.id == Event.endpoint_id)
            .join(Project, Project.id == Endpoint.project_id)
            .join(Delivery, Delivery.event_id == Event.id)
            .where(
                Project.workspace_id == workspace_id,
                Delivery.status == DeliveryStatus.FAILED,
            )
            .order_by(Delivery.started_at.desc())
            .limit(10)
        )
        fail_rows = (await db.execute(fail_events_stmt)).all()

        recent_failures = [
            RecentFailureItem(
                event_id=r.event_id,
                endpoint_id=r.endpoint_id,
                endpoint_name=r.endpoint_name,
                project_name=r.project_name,
                received_at=r.received_at.isoformat() if r.received_at else "",
                error_message=r.error_message,
                response_status=r.response_status,
                attempt_number=r.attempt_number,
            )
            for r in fail_rows
        ]

        return AnalyticsOverview(
            summary=summary,
            daily_chart=daily_points,
            endpoint_health=endpoint_health_items,
            recent_failures=recent_failures,
        )
