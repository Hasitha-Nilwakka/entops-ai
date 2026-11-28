from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.auth import router as auth_router
from app.db.session import get_db

# Initialize FastAPI app
app = FastAPI(title="EnterpriseOps-AI API")

# Include routers
app.include_router(auth_router)

# Allow CORS for localhost:5173
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    allow_origins=["http://localhost:5173"],
)


# Health check endpoint
@app.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:  # noqa: B008
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
    else:
        return {"status": "ok", "database": "connected"}
