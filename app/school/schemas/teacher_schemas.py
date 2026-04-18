from pydantic import BaseModel, EmailStr, SecretStr, field_validator, Field, ConfigDict
import re
from typing import Optional

class AdminUserOut(BaseModel):
    id: int
    email: str
    fullname: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class MakeUserTeacher(BaseModel):
    user_id: int
    school_id: int
    class_ids: list[int]   
    
class CreateTeacher(BaseModel):
  email: EmailStr
  fullname: str
  class_ids: list[int] 


class TeacherOut(BaseModel):
    id: int
    user_id: int
    user: AdminUserOut

    model_config = ConfigDict(from_attributes=True)


class TeacherOutV2(BaseModel):
    id: int
    user_id: int
    user: AdminUserOut
    class_ids: list[str]

    model_config = ConfigDict(from_attributes=True)

class ClassroomMinOut(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)

class TeacherOutV3(BaseModel):
    id: int
    user_id: int
    user: AdminUserOut
    classrooms: list[ClassroomMinOut]

    model_config = ConfigDict(from_attributes=True)

class RowError(BaseModel):
    row: int
    column: str
    error: str


class BulkUploadResult(BaseModel):
    total_rows: int
    success: bool
    errors: list[RowError]
    message: str




class PasswordField(BaseModel):
    password: SecretStr = Field(..., min_length=8) 

    # @field_validator('password')
    # @classmethod
    # def password_complexity(cls, v: SecretStr) -> SecretStr:
    #     # Convert SecretStr back to string for inspection
    #     password_str = v.get_secret_value()
        
    #     if not re.search(r'[A-Z]', password_str):
    #         raise ValueError('Must contain uppercase letter')
    #     if not re.search(r'[0-9]', password_str):
    #         raise ValueError('Must contain digit')
    #     if not re.search(r'[\W_]', password_str):
    #         raise ValueError('Must contain special character')
    #     return v
    

class SendTokenToSeacher(PasswordField): 
  email: EmailStr
  school_id: int


class VerifyToken(BaseModel): 
    email: EmailStr
    token: str 

class StudentOut(BaseModel):
    student_id: int 
    student_name: str 

class ClassroomData(BaseModel):
    classroom_id: int 
    classroom_name: str 
    students: list[StudentOut]

class TeacherClassroomData(BaseModel):
    teacher_id: int 
    teacher_name: str 
    teacher_email: str
    classrooms: list[ClassroomData]


class UpdateTeacher(BaseModel):
    email: EmailStr
    fullname: str
    class_ids: list[int] 
    school_id: int
