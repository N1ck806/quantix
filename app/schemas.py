import re

from pydantic import BaseModel, Field, field_validator


class RegisterSchema(BaseModel):
    first_name: str = Field(min_length=1, max_length=60)
    last_name: str = Field(min_length=1, max_length=60)
    phone: str = Field(min_length=5, max_length=32)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("first_name", "last_name")
    @classmethod
    def no_digits(cls, v):
        if any(ch.isdigit() for ch in v):
            raise ValueError("Имя не должно содержать цифры")
        return v.strip()

    @field_validator("phone")
    @classmethod
    def phone_ok(cls, v):
        digits = re.sub(r"\D", "", v)
        if len(digits) < 9:
            raise ValueError("Некорректный телефон")
        return v.strip()


class TestQuestionSchema(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    correct: str = Field(min_length=1, max_length=200)
    points: int = Field(ge=1, le=100)


class GroupSchema(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=500)


class TestSchema(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)
    pass_score: int = Field(ge=0, le=100)
    gen_count: int = Field(default=5, ge=1, le=50)
    gen_min: int = Field(default=1, ge=-1000, le=1000)
    gen_max: int = Field(default=20, ge=-1000, le=1000)


class MaterialSchema(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=1, max_length=20000)


class ForumTopicSchema(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=5000)


class CommentSchema(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class BookmarkSchema(BaseModel):
    url: str = Field(min_length=1, max_length=500)
    title: str = Field(default="", max_length=200)


class UserUpdateSchema(BaseModel):
    first_name: str = Field(min_length=1, max_length=60)
    last_name: str = Field(min_length=1, max_length=60)
    patronymic: str = Field(default="", max_length=60)
    city: str = Field(default="", max_length=80)
    bio: str = Field(default="", max_length=500)


class AssignmentSchema(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    max_score: int = Field(ge=1, le=1000)
    due_date: str = Field(default="", max_length=32)


class SubmissionSchema(BaseModel):
    content: str = Field(min_length=1, max_length=10000)


class ForumPostSchema(BaseModel):
    body: str = Field(min_length=1, max_length=5000)
