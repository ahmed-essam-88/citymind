from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterIn(BaseModel):
    email: EmailStr
    name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)
    phone: str = Field(default="", max_length=40)

    @field_validator("password")
    @classmethod
    def strong(cls, v):
        if v.isalpha() or v.isdigit():
            raise ValueError("Password must mix letters and digits or symbols")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class ProfileIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=40)
    password: str | None = Field(default=None, min_length=8, max_length=128)


class StatusIn(BaseModel):
    status: str
    note: str = Field(default="", max_length=1000)


class AssignIn(BaseModel):
    worker_id: int
    note: str = Field(default="", max_length=1000)


class CommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


class RateIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=1000)


class ProgressIn(BaseModel):
    status: str  # in_progress | completed
    notes: str = Field(default="", max_length=2000)


class DepartmentIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = ""


class CategoryIn(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9_-]{2,60}$")
    name: str = Field(min_length=2, max_length=120)
    department_id: int | None = None
    base_urgency: int = Field(default=2, ge=1, le=5)
    keywords: list[str] = []


class UserAdminIn(BaseModel):
    role: str | None = None
    department_id: int | None = None
    is_active: bool | None = None


class StaffCreateIn(BaseModel):
    email: EmailStr
    name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)
    role: str
    department_id: int | None = None


class AIReviewIn(BaseModel):
    decision: str  # approved | rejected
    category_slug: str | None = None
