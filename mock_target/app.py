import asyncio
import time
from typing import Any, Dict, List
from fastapi import FastAPI, Header, Query, Request, Response
from fastapi.responses import JSONResponse

app = FastAPI(title="PulseForge Mock Target", version="1.0.0")

# In-memory history for testing and verification
received_requests: List[Dict[str, Any]] = []


@app.get("/health")
async def health():
    return {"status": "ok", "service": "mock-target"}


@app.get("/history")
async def get_history():
    return {"count": len(received_requests), "requests": received_requests}


@app.post("/reset")
async def reset_history():
    received_requests.clear()
    return {"status": "cleared"}


@app.api_route("/webhook", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def receive_webhook(
    request: Request,
    status: int = Query(default=200, description="Desired HTTP response status code"),
    delay: float = Query(default=0.0, description="Delay in seconds before responding"),
    x_mock_status: int | None = Header(default=None),
    x_mock_delay: float | None = Header(default=None),
):
    start_time = time.time()
    
    # Header overrides query parameter if present
    target_status = x_mock_status if x_mock_status is not None else status
    target_delay = x_mock_delay if x_mock_delay is not None else delay

    if target_delay > 0:
        await asyncio.sleep(target_delay)

    body_bytes = await request.body()
    try:
        body_json = await request.json()
    except Exception:
        body_json = None

    body_text = body_bytes.decode("utf-8", errors="replace")

    record = {
        "timestamp": time.time(),
        "method": request.method,
        "url": str(request.url),
        "headers": dict(request.headers),
        "body_json": body_json,
        "body_text": body_text[:1000],
        "response_status": target_status,
        "duration_sec": time.time() - start_time,
    }
    received_requests.append(record)

    # If status is an error code
    if target_status >= 400:
        return JSONResponse(
            status_code=target_status,
            content={
                "error": f"Mock error with status {target_status}",
                "timestamp": record["timestamp"],
            },
        )

    return JSONResponse(
        status_code=target_status,
        content={
            "status": "delivered",
            "message": "Webhook successfully received by mock target",
            "received_headers_count": len(request.headers),
        },
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
