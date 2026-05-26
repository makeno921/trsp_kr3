from pydantic import BaseModel
from typing import Optional

class UserBase(BaseModel):
    username: str

class User(UserBase):
    password: str

class UserInDB(UserBase):
    hashed_password: str
    role: str = "user" # 7.1

class Todo(BaseModel):
    id: Optional[int] = None
    title: str
    description: str
    completed: bool = False