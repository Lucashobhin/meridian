from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.domain import DomainError
from app.modules.catalog.router import router as catalog_router
from app.modules.schools.router import router as schools_router


def register_slice1(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def domain_error(request: Request, exc: DomainError):
        headers = {'WWW-Authenticate': 'Bearer'} if exc.status == 401 else None
        return JSONResponse(status_code=exc.status, content={'detail': exc.code}, headers=headers)

    app.include_router(schools_router)
    app.include_router(catalog_router)
