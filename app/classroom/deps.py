from app.core.config import SessionDep
from app.classroom.services import StudentService

def get_student_service(session: SessionDep) -> StudentService:
    return StudentService(session)
