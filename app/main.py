from fastapi import FastAPI
from app.account.routers import router as account_router
from app.classroom.routers import router as classroom_router
from app.attendance.routers import router as attendance_router
from app.school.routers import router as school_router
from app.analytics.routers import router as analytics_router
from app.teacher.routers import router as teacher_router
from app.student.routers import router as student_router

from fastapi.middleware.cors import CORSMiddleware
from decouple import config
from app.db.logging import setup_logging

setup_logging()

app = FastAPI(title="School Management System")


app.add_middleware(
    CORSMiddleware,
    allow_origins=[config("FRONTEND_URL")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "Welcome to the E-Commerce API"}

app.include_router(account_router, prefix="/api/account", tags=["Account"])
app.include_router(analytics_router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(school_router, prefix="/api/school", tags=["School"])
app.include_router(classroom_router, prefix="/api/classroom", tags=["Classroom"])
app.include_router(attendance_router, prefix="/api/attendance", tags=["Attendance"])
app.include_router(student_router, prefix="/api/student", tags=["Student"])
app.include_router(teacher_router, prefix="/api/teacher", tags=["Teachers"])
