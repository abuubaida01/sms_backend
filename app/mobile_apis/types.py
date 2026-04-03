import strawberry
from typing import Optional

@strawberry.type
class UserType:
    id: int
    email: str
    fullname: Optional[str] = None

@strawberry.type
class BaseResponse:
    success: bool
    message: str

@strawberry.input
class SendTokenInput:
    email: str
    school_id: int
    password: str

@strawberry.input
class VerifyTokenInput:
    email: str
    token: str

@strawberry.input
class LoginInput:
    email: str
    password: str

@strawberry.type
class LoginResponse:
    success: bool
    message: str
    user: Optional[UserType] = None
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
