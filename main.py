import os
from datetime import datetime, timedelta
from fastapi import FastAPI, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.openapi.docs import get_swagger_ui_html
from dotenv import load_dotenv
from slowapi.errors import RateLimitExceeded
from models import User, UserInDB
from auth import (
    auth_user, docs_auth, get_password_hash, fake_users_db,
    create_access_token, get_current_user, require_role,
    limiter, verify_password
)

load_dotenv()

MODE = os.getenv("MODE", "DEV").upper()


if MODE == "DEV":
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
elif MODE == "PROD":
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
else:
    raise ValueError("MODE must be DEV or PROD")

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "Too many requests"}
    )

#6.5
@app.post("/register", response_model=dict)
@limiter.limit("1/minute")
async def register(request: Request, user: User):
    if user.username in fake_users_db:
        raise HTTPException(status_code=409, detail="User already exists")
    hashed = get_password_hash(user.password)
    fake_users_db[user.username] = UserInDB(
        username=user.username,
        hashed_password=hashed,
        role="user"
    )
    return {"message": "New user created"}


@app.post("/login")
@limiter.limit("5/minute")
async def login(request: Request, user: User):
    db_user = fake_users_db.get(user.username)
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    if not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Authorization failed")
    token = create_access_token({"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}