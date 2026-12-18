from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from workmesh.ai.router import router as ai_router
from workmesh.auth.router import router as auth_router
from workmesh.config import settings
from workmesh.dashboard.router import router as dashboard_router
from workmesh.db.session import configure_engine, get_engine
from workmesh.knowledge.router import router as knowledge_router
from workmesh.projects.invitation_router import router as invitation_router
from workmesh.projects.router import router as projects_router
from workmesh.tasks.router import router as tasks_router
from workmesh.updates.router import router as updates_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_engine(settings.database_url)
    try:
        yield
    finally:
        get_engine().dispose()


app = FastAPI(
    title="WorkMesh API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

MAX_JSON_BODY_BYTES = 64 * 1024


@app.middleware("http")
async def limit_json_body_size(request: Request, call_next):
    content_type = (request.headers.get("content-type") or "").lower()
    if content_type.startswith("application/json"):
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > MAX_JSON_BODY_BYTES:
            return JSONResponse(
                status_code=400,
                content={
                    "detail": "Validation failed",
                    "code": "VALIDATION_ERROR",
                    "field_errors": [{"field": "body", "message": "Request body exceeds 64 KB"}],
                },
            )
        if not length:
            body = await request.body()
            if len(body) > MAX_JSON_BODY_BYTES:
                return JSONResponse(
                    status_code=400,
                    content={
                        "detail": "Validation failed",
                        "code": "VALIDATION_ERROR",
                        "field_errors": [
                            {"field": "body", "message": "Request body exceeds 64 KB"}
                        ],
                    },
                )
            # Rebuild receive so downstream can read body.
            async def receive() -> dict:
                return {"type": "http.request", "body": body, "more_body": False}

            request = Request(request.scope, receive)
    return await call_next(request)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault("Cross-Origin-Resource-Policy", "same-site")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    )
    if request.url.scheme == "https":
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail
    if isinstance(detail, dict) and "detail" in detail and "code" in detail:
        payload = detail
    else:
        payload = {"detail": str(detail), "code": "HTTP_ERROR"}
    return JSONResponse(status_code=exc.status_code, content=payload, headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    field_errors = []
    for err in exc.errors():
        loc = err.get("loc", [])
        field = ".".join(str(x) for x in loc if x not in {"body", "query", "path"})
        field_errors.append({"field": field or "body", "message": err.get("msg", "Invalid value")})
    return JSONResponse(
        status_code=400,
        content={
            "detail": "Validation failed",
            "code": "VALIDATION_ERROR",
            "field_errors": field_errors,
        },
    )


@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(_request: Request, _exc: SQLAlchemyError) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Database service is temporarily unavailable.",
            "code": "DATABASE_UNAVAILABLE",
        },
        headers={"Retry-After": "1"},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error.", "code": "INTERNAL_ERROR"},
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(auth_router)
app.include_router(projects_router)
app.include_router(dashboard_router)
app.include_router(invitation_router)
app.include_router(tasks_router)
app.include_router(updates_router)
app.include_router(ai_router)
app.include_router(knowledge_router)
