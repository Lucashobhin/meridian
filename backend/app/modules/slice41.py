from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from app.modules.package_offerings.router import router


def register_slice41(app: FastAPI):
    original = app.exception_handlers[RequestValidationError]

    @app.exception_handler(RequestValidationError)
    async def safe_validation(request: Request, exc: RequestValidationError):
        if request.url.path.startswith('/package-offerings/'):
            return JSONResponse(status_code=422, content={'detail': [
                {'loc': e['loc'], 'type': e['type']} for e in exc.errors()
            ]})
        return await original(request, exc)

    app.include_router(router)
