import time
from collections import defaultdict

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="API do Nutri AI — nutrição inteligente para o dia a dia angolano.",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Minimal in-memory rate limiter (per-IP sliding window) ---
# Good enough for local/dev. Fase 6 substitui isto por Redis (multi-instância).
_RATE_LIMIT_WINDOW_SECONDS = 60
_RATE_LIMIT_MAX_REQUESTS = 120
_request_log: dict[str, list[float]] = defaultdict(list)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    window_start = now - _RATE_LIMIT_WINDOW_SECONDS

    bucket = _request_log[client_ip]
    while bucket and bucket[0] < window_start:
        bucket.pop(0)

    if len(bucket) >= _RATE_LIMIT_MAX_REQUESTS:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Demasiados pedidos. Tente novamente em instantes."},
        )

    bucket.append(now)
    return await call_next(request)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Garante que qualquer erro inesperado devolve JSON (com `detail`), nunca
    o texto puro genérico do Starlette — o frontend depende de poder ler
    `error.response.data.detail` para mostrar uma mensagem útil."""
    if settings.DEBUG:
        import traceback

        traceback.print_exception(exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Erro interno. Tenta novamente em instantes."},
    )


@app.get("/health", tags=["Infra"])
async def health_check():
    return {"status": "ok", "env": settings.APP_ENV}


app.include_router(api_router, prefix=settings.API_V1_PREFIX)
