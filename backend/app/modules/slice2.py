from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from app.modules.agreements.router import router as agreements_router
from app.modules.onboarding.router import router as onboarding_router
from app.modules.compliance.router import router as compliance_router
from app.modules.engagement.router import router as engagement_router
from app.modules.dashboard.router import router as dashboard_router


def register_slice2(app: FastAPI):
    # Preserve existing auth validation redaction; also avoid echoing document
    # contents, parent concerns and other user inputs in new validation errors.
    original = app.exception_handlers[RequestValidationError]

    @app.exception_handler(RequestValidationError)
    async def safe_validation(request: Request, exc: RequestValidationError):
        if request.url.path.startswith(('/agreements', '/milestones', '/compliance', '/evidence', '/parent-cases', '/pta')):
            return JSONResponse(status_code=422, content={'detail': [{'loc': e['loc'], 'type': e['type']} for e in exc.errors()]})
        return await original(request, exc)

    for router in (agreements_router, onboarding_router, compliance_router, engagement_router, dashboard_router):
        app.include_router(router)
