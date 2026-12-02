from datetime import date
from typing import Annotated
from pydantic import BaseModel, StringConstraints, field_validator, model_validator, ConfigDict
import re

Name = Annotated[str, StringConstraints(strip_whitespace=True,min_length=1,max_length=100)]

class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')

class Credentials(StrictModel):
    email: Annotated[str,StringConstraints(strip_whitespace=True,min_length=3,max_length=254)]
    password: Annotated[str,StringConstraints(min_length=8,max_length=128)]
    @field_validator('email')
    @classmethod
    def email_format(cls,v):
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',v):
            raise ValueError('Enter a valid email address.')
        return v.lower()

class SubjectCreate(StrictModel):
    name: Name
    exam_date: date

class PatchModel(StrictModel):
    @model_validator(mode='after')
    def nonempty(self):
        if not self.model_fields_set or any(getattr(self,k) is None for k in self.model_fields_set):
            raise ValueError('Provide at least one field; null is not allowed.')
        return self

class SubjectPatch(PatchModel):
    name: Name | None = None
    exam_date: date | None = None

class TopicCreate(StrictModel):
    title: Name
    completed: bool = False

class TopicPatch(PatchModel):
    title: Name | None = None
    completed: bool | None = None
