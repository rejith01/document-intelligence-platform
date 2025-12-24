from pydantic import BaseModel
from app.models.role import Role

class User(BaseModel):
    id: int
    role: Role