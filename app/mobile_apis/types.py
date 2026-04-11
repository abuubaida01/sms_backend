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

@strawberry.type
class StudentOut:
    student_id: int 
    student_name: str 

@strawberry.type
class ClassroomData:
    classroom_id: int 
    classroom_name: str 
    students: list[StudentOut]

@strawberry.type
class TeacherClassroomData:
    teacher_id: int 
    teacher_name: str 
    teacher_email: str
    classrooms: list[ClassroomData]
