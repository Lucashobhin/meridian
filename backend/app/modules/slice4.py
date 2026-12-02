from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.modules.service_requests.router import router


def register_slice4(app: FastAPI):
    original = app.exception_handlers[RequestValidationError]

    @app.exception_handler(RequestValidationError)
    async def safe_validation(request: Request, exc: RequestValidationError):
        if request.url.path == '/service-requests' or request.url.path.startswith('/service-requests/'):
            return JSONResponse(status_code=422, content={'detail': [
                {'loc': e['loc'], 'type': e['type']} for e in exc.errors()
            ]})
        return await original(request, exc)

    app.include_router(router)
