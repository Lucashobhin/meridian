from fastapi import Depends, FastAPI, HTTPException
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.router import router as auth_router

app = FastAPI(title="Meridian API")
app.include_router(auth_router)


@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="DATABASE_UNAVAILABLE")

    return {"status": "ok", "database": "connected"}


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc: RequestValidationError):
    if request.url.path in ("/auth/login", "/auth/users"):
        return JSONResponse(
            status_code=422,
            content={
                "detail": [
                    {"loc": error["loc"], "type": error["type"]}
                    for error in exc.errors()
                ]
            },
        )
    return await request_validation_exception_handler(request, exc)

# Meridian slice 1 routes
from app.modules.slice1 import register_slice1
register_slice1(app)

# Meridian slice 2 routes
from app.modules.slice2 import register_slice2
register_slice2(app)

# Meridian slice 3: local frontend CORS
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173", "http://localhost:5173",
        "http://127.0.0.1:4173", "http://localhost:4173",
    ],
    allow_methods=["GET", "POST", "PATCH", "PUT", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
    allow_credentials=False,
)

# Meridian slice 4 routes
from app.modules.slice4 import register_slice4
register_slice4(app)

# Meridian slice 4.1 routes
from app.modules.slice41 import register_slice41
register_slice41(app)

# Meridian slice 5 routes
from app.modules.slice5 import register_slice5
register_slice5(app)

# Meridian slice 6 routes
from app.modules.slice6 import register_slice6
register_slice6(app)

# Meridian slice 6.1 routes
from app.modules.slice61 import register_slice61
register_slice61(app)
