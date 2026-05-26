import os
import secrets
from datetime import datetime, timedelta
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBasic, HTTPBasicCredentials, HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from slowapi import Limiter
from slowapi.util import get_remote_address
import jwt
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError
from models import UserInDB, User

# 6.2
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
fake_users_db: dict[str, UserInDB] = {}

def get_password_hash(password: str):
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str):
    return pwd_context.verify(plain_password, hashed_password)

# 6.5
limiter = Limiter(key_func=get_remote_address)

#6.1-6.2
security = HTTPBasic()

def auth_user(credentials: HTTPBasicCredentials = Depends(security)):
    username = credentials.username
    password = credentials.password

    user = fake_users_db.get(username)
    if (not user or
        not verify_password(password, user.hashed_password) or
        not secrets.compare_digest(username.encode(), user.username.encode())):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return user

#6.3
def docs_auth(credentials: HTTPBasicCredentials = Depends(security)):
    docs_user = os.getenv("DOCS_USER")
    docs_pass = os.getenv("DOCS_PASSWORD")
    if not docs_user or not docs_pass:
        return
    if (not secrets.compare_digest(credentials.username.encode(), docs_user.encode()) or
        not secrets.compare_digest(credentials.password.encode(), docs_pass.encode())):
        raise HTTPException(
            status_code=401,
            detail="Invalid docs credentials",
            headers={"WWW-Authenticate": "Basic"},
        )

#6.4-6.5
bearer = HTTPBearer()

JWT_SECRET = os.getenv("JWT_SECRET_KEY", "secretkeyforjwt")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = 30

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except (ExpiredSignatureError, InvalidTokenError):
        raise HTTPException(status_code=401, detail="Token expired or invalid")
    user = fake_users_db.get(username)
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

#7.1
def require_role(required_role: str):
    def role_checker(current_user: UserInDB = Depends(get_current_user)):
        if current_user.role != required_role and current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    return role_checker