import asyncio
from contextlib import asynccontextmanager, suppress
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from .api import router
from .auth import router as auth_router, User
from .services import speech, operations
from fastapi.concurrency import run_in_threadpool
from .repositories.db import DEFAULT_DB, ROOT, initialize

load_dotenv(ROOT / ".env", encoding="utf-8-sig")


@asynccontextmanager
async def lifespan(app):
    initialize(app.state.db_path)
    worker = asyncio.create_task(operations.loop(app.state.db_path)) if app.state.db_path == DEFAULT_DB else None
    try:
        yield
    finally:
        if worker:
            worker.cancel()
            with suppress(asyncio.CancelledError):
                await worker


def create_app(path=DEFAULT_DB):
    app = FastAPI(title="KTB", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.state.db_path = path

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        host = request.headers.get("host", "")
        if host != f"127.0.0.1:{request.scope['server'][1]}" or request.headers.get(
                "origin", "http://" + host) != "http://" + host:
            return JSONResponse({"error": "접근 제한"}, 403)
        if request.method in {"POST", "PUT"}:
            audio = request.url.path == "/api/speech"
            expected = "audio/webm" if audio else "application/json"
            if request.headers.get("content-type", "").split(";")[0] != expected:
                return JSONResponse({"error": expected + " 필요"}, 415)
            if not audio and len(await request.body()) > 32768:
                return JSONResponse({"error": "요청이 너무 큽니다."}, 413)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-src https://www.google.com/maps/embed "
            "https://www.google.com/maps/embed/; base-uri 'none'; frame-ancestors 'none'")
        return response

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return JSONResponse({"error": exc.detail}, exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        if any(e["type"] == "json_invalid" for e in exc.errors()):
            return JSONResponse({"error": "JSON 오류"}, 400)
        return JSONResponse({"error": "입력값을 확인하세요."}, 422)

    @app.get("/api/speech")
    def speech_status(user: User):
        return {"ready": speech.ready()}

    @app.post("/api/speech")
    async def recognize(request: Request, user: User, language: Literal["ko", "en"] = "ko"):
        data = bytearray()
        async for chunk in request.stream():
            if len(data) + len(chunk) > 1024 * 1024:
                raise HTTPException(413, "녹음 용량 초과")
            data.extend(chunk)
        if not data.startswith(b"\x1a\x45\xdf\xa3"):
            raise HTTPException(422, "WebM 녹음이 필요합니다.")
        return await run_in_threadpool(speech.transcribe, bytes(data), language)

    app.include_router(auth_router)
    app.include_router(router, prefix="/api")
    app.include_router(router, include_in_schema=False)
    app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True))
    return app


app = create_app()
