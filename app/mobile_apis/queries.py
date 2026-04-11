import strawberry
from app.school.services.teacher_services import get_teacher_classroom_student_data
from fastapi import Request
from strawberry.types import Info
from app.mobile_apis.types import TeacherClassroomData
from sqlalchemy.ext.asyncio import AsyncSession

@strawberry.type
class Query:
    @strawberry.field
    def hello(self) -> str:
        return "Hello from AMS Mobile GraphQL API!"

    @strawberry.field
    def get_teacher_classroom_student_data(self, teacher_id: int, info: Info) -> TeacherClassroomData:
        session: AsyncSession = info.context.get("session")
        return get_teacher_classroom_student_data(session, teacher_id)