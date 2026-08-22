import asyncio
from datetime import datetime, timedelta, timezone
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger, setup_logging
from app.core.security import generate_endpoint_credentials, hash_password
from app.db.session import AsyncSessionLocal
from app.models.audit_log import AuditAction, AuditLog
from app.models.delivery import Delivery, DeliveryStatus
from app.models.endpoint import Endpoint
from app.models.event import Event, EventStatus
from app.models.project import Project
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole

setup_logging()
logger = get_logger("seed")


async def run_seed():
    logger.info("Запуск заполнения базы данных демонстрационными данными...")

    async with AsyncSessionLocal() as db:
        # 1. Проверяем наличие демо-пользователя
        stmt = select(User).where(User.email == "demo@example.com")
        demo_user = (await db.execute(stmt)).scalar_one_or_none()

        if not demo_user:
            demo_user = User(
                email="demo@example.com",
                password_hash=hash_password("DemoPassword123!"),
                first_name="Александр",
                last_name="Иванов",
                is_active=True,
                last_login_at=datetime.now(timezone.utc),
            )
            db.add(demo_user)
            await db.flush()
            logger.info("Создан демо-пользователь: demo@example.com")

        # 2. Создаем демо-воркспейс
        ws_stmt = select(Workspace).where(Workspace.slug == "demo-workspace")
        workspace = (await db.execute(ws_stmt)).scalar_one_or_none()

        if not workspace:
            workspace = Workspace(
                name="PulseForge Демо Пространство",
                slug="demo-workspace",
                retention_days=30,
            )
            db.add(workspace)
            await db.flush()

            member = WorkspaceMember(
                workspace_id=workspace.id,
                user_id=demo_user.id,
                role=WorkspaceRole.OWNER,
            )
            db.add(member)
            await db.flush()
            logger.info("Создано рабочее пространство: PulseForge Демо Пространство")

        # 3. Создаем демо-проекты
        p1_stmt = select(Project).where(Project.slug == "payments-integration", Project.workspace_id == workspace.id)
        project_payments = (await db.execute(p1_stmt)).scalar_one_or_none()
        if not project_payments:
            project_payments = Project(
                workspace_id=workspace.id,
                name="Платежные интеграции",
                slug="payments-integration",
                description="Мониторинг вебхуков от платежных провайдеров и эквайринга",
                is_active=True,
            )
            db.add(project_payments)
            await db.flush()

        p2_stmt = select(Project).where(Project.slug == "crm-notifications", Project.workspace_id == workspace.id)
        project_crm = (await db.execute(p2_stmt)).scalar_one_or_none()
        if not project_crm:
            project_crm = Project(
                workspace_id=workspace.id,
                name="CRM и Уведомления",
                slug="crm-notifications",
                description="События изменений статусов клиентов и рассылок",
                is_active=True,
            )
            db.add(project_crm)
            await db.flush()

        # 4. Создаем демо-эндпоинты
        ep1_stmt = select(Endpoint).where(Endpoint.project_id == project_payments.id, Endpoint.name == "Stripe Checkout Webhook")
        ep_stripe = (await db.execute(ep1_stmt)).scalar_one_or_none()
        if not ep_stripe:
            pk, sec = generate_endpoint_credentials()
            ep_stripe = Endpoint(
                project_id=project_payments.id,
                name="Stripe Checkout Webhook",
                public_key=pk,
                target_url=settings.MOCK_TARGET_URL,
                secret=sec,
                is_active=True,
                timeout_seconds=10,
                max_retries=3,
                retry_backoff_seconds=5,
            )
            db.add(ep_stripe)
            await db.flush()
            logger.info("Создан эндпоинт Stripe", public_key=pk)

        ep2_stmt = select(Endpoint).where(Endpoint.project_id == project_crm.id, Endpoint.name == "Telegram Bot Updates")
        ep_telegram = (await db.execute(ep2_stmt)).scalar_one_or_none()
        if not ep_telegram:
            pk2, sec2 = generate_endpoint_credentials()
            ep_telegram = Endpoint(
                project_id=project_crm.id,
                name="Telegram Bot Updates",
                public_key=pk2,
                target_url=settings.MOCK_TARGET_URL,
                secret=sec2,
                is_active=True,
                timeout_seconds=5,
                max_retries=2,
                retry_backoff_seconds=3,
            )
            db.add(ep_telegram)
            await db.flush()
            logger.info("Создан эндпоинт Telegram", public_key=pk2)

        # 5. Создаем историю событий и доставок за последние 5 дней
        now = datetime.now(timezone.utc)
        events_count_stmt = select(Event.id).where(Event.endpoint_id == ep_stripe.id)
        existing_events = (await db.execute(events_count_stmt)).all()

        if len(existing_events) < 5:
            logger.info("Генерация демонстрационных событий и доставок...")
            sample_types = ["payment_intent.succeeded", "charge.refunded", "customer.subscription.created", "invoice.payment_failed"]

            for day_offset in range(5, -1, -1):
                day_time = now - timedelta(days=day_offset, hours=2)
                for idx, ev_type in enumerate(sample_types):
                    ev_time = day_time + timedelta(minutes=idx * 30)
                    is_failed = (day_offset == 1 and ev_type == "invoice.payment_failed")

                    event = Event(
                        endpoint_id=ep_stripe.id,
                        external_event_id=f"evt_demo_{day_offset}_{idx}",
                        event_type=ev_type,
                        request_method="POST",
                        content_type="application/json",
                        headers={"User-Agent": "Stripe/1.0 (+https://stripe.com/docs/webhooks)", "Content-Type": "application/json"},
                        payload={"id": f"ch_demo_{day_offset}_{idx}", "object": "charge", "amount": 4990, "currency": "rub", "status": "succeeded"},
                        source_ip="198.51.100.42",
                        received_at=ev_time,
                        status=EventStatus.FAILED if is_failed else EventStatus.DELIVERED,
                    )
                    db.add(event)
                    await db.flush()

                    # Добавляем доставку
                    delivery = Delivery(
                        event_id=event.id,
                        attempt_number=1,
                        status=DeliveryStatus.FAILED if is_failed else DeliveryStatus.SUCCESS,
                        started_at=ev_time,
                        finished_at=ev_time + timedelta(milliseconds=120),
                        duration_ms=120 if not is_failed else 2500,
                        response_status=500 if is_failed else 200,
                        response_headers={"content-type": "application/json"},
                        response_body='{"error": "Internal Mock Target Error"}' if is_failed else '{"status": "delivered"}',
                        error_message="Целевой эндпоинт вернул HTTP 500" if is_failed else None,
                        is_manual_replay=False,
                    )
                    db.add(delivery)

            ep_stripe.last_event_at = now
            ep_telegram.last_event_at = now

        # 6. Записываем демонстрационные записи аудита
        log_count_stmt = select(AuditLog.id).where(AuditLog.workspace_id == workspace.id)
        if len((await db.execute(log_count_stmt)).all()) < 2:
            db.add(
                AuditLog(
                    workspace_id=workspace.id,
                    user_id=demo_user.id,
                    action=AuditAction.USER_LOGIN,
                    entity_type="User",
                    entity_id=str(demo_user.id),
                    metadata_json={"email": demo_user.email},
                    ip_address="127.0.0.1",
                )
            )

        await db.commit()
        logger.info("Демонстрационные данные успешно загружены.")


if __name__ == "__main__":
    asyncio.run(run_seed())
