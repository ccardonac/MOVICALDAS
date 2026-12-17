"""Controles ASGI de seguridad para solicitudes y respuestas del servidor."""

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from movicaldas.infrastructure.security.limits import RateLimiter
from movicaldas.shared.config import Settings

MAX_API_BODY = 64 * 1024


class SecurityMiddleware:
    """Aplica origen, tipo de entrada, límites locales, CSP y no caché de identidad."""

    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        self.app = app
        self.settings = settings
        self.limiter = RateLimiter()
        self.websocket_origin = settings.public_origin.replace("http", "ws", 1)

    async def reject(
        self, scope: Scope, receive: Receive, send: Send, code: int, message: str
    ) -> None:
        """Conserva las respuestas de error pequeñas y sin detalles del servidor."""
        headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
        if code == 429:
            headers["Retry-After"] = "60"
        await JSONResponse({"detail": message}, code, headers=headers)(scope, receive, send)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in {"http", "websocket"}:
            await self.app(scope, receive, send)
            return
        headers = Headers(scope=scope)
        origin = headers.get("origin")
        path = scope["path"]
        if scope["type"] == "websocket":
            if origin and origin != self.settings.public_origin:
                await send({"type": "websocket.close", "code": 1008})
            else:
                await self.app(scope, receive, send)
            return

        if path.startswith("/api/v1/"):
            method = scope["method"]
            client = scope.get("client")
            client_host = client[0] if client else "unknown"
            auth = path.startswith("/api/v1/auth/") and method == "POST"
            key = f"{client_host}:{'identity' if auth else 'api'}"
            if not self.limiter.allow(key, 18 if auth else 300):
                await self.reject(
                    scope, receive, send, 429, "Demasiadas solicitudes. Intenta después."
                )
                return
            if method not in {"GET", "HEAD", "OPTIONS"}:
                if (origin and origin != self.settings.public_origin) or (
                    headers.get("sec-fetch-site") == "cross-site"
                ):
                    await self.reject(
                        scope, receive, send, 403, "Origen de solicitud no permitido."
                    )
                    return
                checked_receive = await self.read_bounded_json(scope, receive, send, headers)
                if checked_receive is None:
                    return
                receive = checked_receive

        async def secured_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                security = MutableHeaders(scope=message)
                security["X-Content-Type-Options"] = "nosniff"
                security["X-Frame-Options"] = "DENY"
                security["Referrer-Policy"] = "strict-origin-when-cross-origin"
                security["Permissions-Policy"] = "geolocation=(self), camera=(), microphone=()"
                documentation = path in {"/api/docs", "/api/docs/oauth2-redirect", "/api/redoc"}
                scripts = (
                    "'self' 'unsafe-inline' https://cdn.jsdelivr.net" if documentation else "'self'"
                )
                images = " https://fastapi.tiangolo.com" if documentation else ""
                security["Content-Security-Policy"] = (
                    f"default-src 'self'; script-src {scripts}; style-src 'self' 'unsafe-inline' "
                    "https://fonts.googleapis.com https://cdn.jsdelivr.net; "
                    f"img-src 'self' data: blob: https://tile.openstreetmap.org{images}; "
                    "font-src 'self' https://fonts.gstatic.com; object-src 'none'; "
                    f"connect-src 'self' {self.websocket_origin}; frame-ancestors 'none'; "
                    "base-uri 'self'; form-action 'self'"
                )
                if path.startswith(
                    (
                        "/api/v1/auth",
                        "/api/v1/users",
                        "/api/v1/admin",
                        "/api/v1/driver",
                        "/api/v1/operations/",
                        "/runtime.json",
                    )
                ):
                    security["Cache-Control"] = "no-store"
                if self.settings.secure_cookies:
                    security["Strict-Transport-Security"] = "max-age=31536000"
            await send(message)

        await self.app(scope, receive, secured_send)

    async def read_bounded_json(
        self, scope: Scope, receive: Receive, send: Send, headers: Headers
    ) -> Receive | None:
        """Limita incluso cuerpos sin Content-Length y permite escrituras sin cuerpo."""
        raw_length = headers.get("content-length", "0")
        if not raw_length.isdecimal() or len(raw_length) > 9 or int(raw_length) > MAX_API_BODY:
            await self.reject(scope, receive, send, 413, "Solicitud demasiado grande.")
            return None
        if headers.get("content-encoding") not in {None, "identity"}:
            await self.reject(scope, receive, send, 415, "Compresión de solicitud no admitida.")
            return None
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return None
            body.extend(message.get("body", b""))
            if len(body) > MAX_API_BODY:
                await self.reject(scope, receive, send, 413, "Solicitud demasiado grande.")
                return None
            if not message.get("more_body"):
                break
        if (
            body
            and headers.get("content-type", "").split(";", 1)[0].strip().lower()
            != "application/json"
        ):
            await self.reject(
                scope, receive, send, 415, "Envía los datos con formato application/json."
            )
            return None

        async def replay() -> Message:
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        return replay
