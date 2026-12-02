from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from app.modules.invitations.router import router


def register_slice61(app: FastAPI):
    original = app.exception_handlers[RequestValidationError]

    @app.exception_handler(RequestValidationError)
    async def safe_validation(request: Request, exc: RequestValidationError):
        if request.url.path.startswith('/school-invitations/'):
            return JSONResponse(status_code=422, content={'detail': [{'loc': e['loc'], 'type': e['type']} for e in exc.errors()]}, headers={'Cache-Control': 'no-store'})
        return await original(request, exc)

    app.include_router(router)
