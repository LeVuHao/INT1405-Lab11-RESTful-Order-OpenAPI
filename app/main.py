"""
FastAPI Main Application
Includes Execution Trace Middleware matching Slide 39 Lab Specification.
"""

import sys
import time
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.openapi.utils import get_openapi

from app.config import API_DESCRIPTION, API_PREFIX, API_TITLE, API_VERSION
from app.routers import auth_router, orders_router

app = FastAPI(
    title=API_TITLE,
    version=API_VERSION,
    description=API_DESCRIPTION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# CORS middleware for cross-origin client integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def execution_trace_logging_middleware(request: Request, call_next):
    """
    Custom Trace Logging Middleware.
    Outputs standard server console execution traces matching Slide 39 format:
      [HTTP GET /api/v1/orders/102] -> 200 OK | Payload + HATEOAS _links returned.
      [HTTP POST /api/v1/orders/102/pay] -> JWT Validated | State Updated to PAID.
      [HTTP DELETE /api/v1/orders/102] -> 409 Conflict | Cannot delete paid order.
    """
    start_time = time.time()
    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000

    path = request.url.path
    method = request.method
    status_code = response.status_code

    # Identify and format trace messages according to Lecture 11 Slide 39
    note = ""
    if method == "GET" and path == f"{API_PREFIX}/orders" and status_code == 200:
        note = "Order collection + HATEOAS _links returned."
    elif method == "GET" and path.startswith(f"{API_PREFIX}/orders/") and status_code == 200:
        note = "Payload + HATEOAS _links returned."
    elif method == "POST" and path.endswith("/pay") and status_code == 200:
        note = "JWT Validated | State Updated to PAID."
    elif method == "POST" and path.endswith("/ship") and status_code == 200:
        note = "JWT Validated | State Updated to SHIPPED."
    elif method == "POST" and path.endswith("/cancel") and status_code == 200:
        note = "JWT Validated | State Updated to CANCELLED."
    elif method == "DELETE" and path.startswith(f"{API_PREFIX}/orders/") and status_code == 409:
        note = "Cannot delete paid order."
    elif method == "DELETE" and path.startswith(f"{API_PREFIX}/orders/") and status_code == 200:
        note = "Order deleted successfully."
    elif method == "POST" and path == f"{API_PREFIX}/orders" and status_code == 201:
        note = "Payload Validated | Order Created + HATEOAS _links."
    elif method == "POST" and path == f"{API_PREFIX}/auth/login" and status_code == 200:
        note = "Credentials Validated | JWT Bearer Token Issued."
    elif status_code == 401:
        note = "Unauthorized | Missing or Invalid JWT Token."
    elif status_code == 404:
        note = "Resource not found in repository."
    elif status_code == 400:
        note = "Bad Request | Invalid state transition or data."

    status_phrase = {
        200: "200 OK",
        201: "201 Created",
        400: "400 Bad Request",
        401: "401 Unauthorized",
        404: "404 Not Found",
        409: "409 Conflict",
        422: "422 Unprocessable Entity",
        500: "500 Internal Server Error",
    }.get(status_code, str(status_code))

    trace_line = (
        f"[HTTP {method} {path}] -> {status_phrase}"
        + (f" | {note}" if note else "")
    )
    print(trace_line, flush=True)

    return response


# Include Routers
app.include_router(auth_router.router, prefix=API_PREFIX)
app.include_router(orders_router.router, prefix=API_PREFIX)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Map Pydantic request validation errors to 400 Bad Request per lab rubric."""
    return JSONResponse(
        status_code=400,
        content={"detail": exc.errors()},
    )


@app.get("/", include_in_schema=False)
def root():
    """Redirect root access directly to interactive Swagger UI documentation."""
    return RedirectResponse(url="/docs")


def _downgrade_to_openapi_30(node):
    """Convert JSON Schema 2020-12 / OpenAPI 3.1 constructs to strict OpenAPI 3.0.3."""
    if isinstance(node, list):
        return [_downgrade_to_openapi_30(item) for item in node]
    if not isinstance(node, dict):
        return node

    out = {}
    for k, v in node.items():
        if k == "exclusiveMinimum" and isinstance(v, (int, float)) and not isinstance(v, bool):
            out["minimum"] = v
            out["exclusiveMinimum"] = True
        elif k == "exclusiveMaximum" and isinstance(v, (int, float)) and not isinstance(v, bool):
            out["maximum"] = v
            out["exclusiveMaximum"] = True
        else:
            out[k] = _downgrade_to_openapi_30(v)

    if "anyOf" in out and isinstance(out["anyOf"], list):
        non_null = [s for s in out["anyOf"] if s != {"type": "null"}]
        has_null = len(non_null) < len(out["anyOf"])
        if has_null and len(non_null) == 1 and isinstance(non_null[0], dict):
            merged = dict(non_null[0])
            out.pop("anyOf")
            merged["nullable"] = True
            for k, v in out.items():
                merged.setdefault(k, v)
            return merged
    return out


def custom_openapi():
    """Configure OpenAPI 3.0 schema with JWT Bearer Authentication definition."""
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=API_TITLE,
        version=API_VERSION,
        description=API_DESCRIPTION,
        routes=app.routes,
    )

    openapi_schema = _downgrade_to_openapi_30(openapi_schema)

    # Enforce OpenAPI 3.0 specification version according to Lab requirement #5
    openapi_schema["openapi"] = "3.0.3"

    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Enter JWT Bearer token obtained from POST /api/v1/auth/login",
        }
    }

    # Apply BearerAuth globally to secured routes
    for path, methods in openapi_schema["paths"].items():
        if not path.endswith("/login") and path != "/":
            for method in methods.values():
                method["security"] = [{"BearerAuth": []}]

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi
