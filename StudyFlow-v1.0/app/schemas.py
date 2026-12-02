from datetime import date
from pydantic import BaseModel, Field

class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)

class SubjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    exam_date: date | None = None

class TopicCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)

class TopicUpdate(BaseModel):
    completed: bool
