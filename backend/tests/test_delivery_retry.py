import json
import pytest
import httpx
from unittest.mock import AsyncMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery import DeliveryStatus
from app.models.endpoint import Endpoint
from app.models.event import Event, EventStatus
from app.services.delivery_service import DeliveryService


@pytest.mark.asyncio
async def test_delivery_success_200(db_session: AsyncSession, test_endpoint: Endpoint):
    event = Event(
        endpoint_id=test_endpoint.id,
        event_type="test.event",
        request_method="POST",
        content_type="application/json",
        headers={"Content-Type": "application/json"},
        payload={"msg": "hello"},
        status=EventStatus.RECEIVED,
    )
    db_session.add(event)
    await db_session.flush()

    mock_resp = httpx.Response(
        status_code=200,
        headers={"Content-Type": "application/json"},
        text='{"status": "ok"}',
        request=httpx.Request("POST", test_endpoint.target_url),
    )

    with patch("httpx.AsyncClient.request", new_callable=AsyncMock) as mock_req:
        mock_req.return_value = mock_resp

        delivery, should_retry = await DeliveryService.execute_delivery(
            db=db_session,
            event_id=event.id,
        )

        assert delivery is not None
        assert delivery.status == DeliveryStatus.SUCCESS
        assert delivery.response_status == 200
        assert event.status == EventStatus.DELIVERED
        assert should_retry is False


@pytest.mark.asyncio
async def test_delivery_retryable_500(db_session: AsyncSession, test_endpoint: Endpoint):
    event = Event(
        endpoint_id=test_endpoint.id,
        event_type="test.fail",
        request_method="POST",
        content_type="application/json",
        headers={"Content-Type": "application/json"},
        payload={"msg": "fail"},
        status=EventStatus.RECEIVED,
    )
    db_session.add(event)
    await db_session.flush()

    mock_resp = httpx.Response(
        status_code=500,
        headers={"Content-Type": "application/json"},
        text='{"error": "Internal Error"}',
        request=httpx.Request("POST", test_endpoint.target_url),
    )

    with patch("httpx.AsyncClient.request", new_callable=AsyncMock) as mock_req:
        mock_req.return_value = mock_resp

        delivery, should_retry = await DeliveryService.execute_delivery(
            db=db_session,
            event_id=event.id,
        )

        assert delivery is not None
        assert delivery.status == DeliveryStatus.FAILED
        assert delivery.response_status == 500
        assert event.status == EventStatus.PROCESSING
        assert should_retry is True


@pytest.mark.asyncio
async def test_delivery_non_retryable_400(db_session: AsyncSession, test_endpoint: Endpoint):
    event = Event(
        endpoint_id=test_endpoint.id,
        event_type="test.bad",
        request_method="POST",
        content_type="application/json",
        headers={"Content-Type": "application/json"},
        payload={"msg": "bad"},
        status=EventStatus.RECEIVED,
    )
    db_session.add(event)
    await db_session.flush()

    mock_resp = httpx.Response(
        status_code=400,
        headers={"Content-Type": "application/json"},
        text='{"error": "Bad Request"}',
        request=httpx.Request("POST", test_endpoint.target_url),
    )

    with patch("httpx.AsyncClient.request", new_callable=AsyncMock) as mock_req:
        mock_req.return_value = mock_resp

        delivery, should_retry = await DeliveryService.execute_delivery(
            db=db_session,
            event_id=event.id,
        )

        assert delivery is not None
        assert delivery.status == DeliveryStatus.FAILED
        assert delivery.response_status == 400
        assert event.status == EventStatus.FAILED
        assert should_retry is False


@pytest.mark.asyncio
async def test_delivery_timeout_retryable(db_session: AsyncSession, test_endpoint: Endpoint):
    event = Event(
        endpoint_id=test_endpoint.id,
        event_type="test.timeout",
        request_method="POST",
        content_type="application/json",
        headers={},
        payload={"msg": "timeout"},
        status=EventStatus.RECEIVED,
    )
    db_session.add(event)
    await db_session.flush()

    with patch("httpx.AsyncClient.request", new_callable=AsyncMock) as mock_req:
        mock_req.side_effect = httpx.TimeoutException("Connection timed out")

        delivery, should_retry = await DeliveryService.execute_delivery(
            db=db_session,
            event_id=event.id,
        )

        assert delivery is not None
        assert delivery.status == DeliveryStatus.FAILED
        assert "таймаут" in delivery.error_message.lower() or "timeout" in delivery.error_message.lower()
        assert should_retry is True
