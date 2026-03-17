from fastapi import FastAPI
from app.account.routers import router as account_router
from app.classroom.routers import router as classroom_router
from app.attendance.routers import router as attendance_router
from app.school.routers import router as school_router
from fastapi.middleware.cors import CORSMiddleware
from decouple import config
from app.school.exceptions import SchoolAlreadyExistsError, school_exception_handler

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
app.include_router(school_router, prefix="/api/school", tags=["School"])
app.include_router(classroom_router, prefix="/api/classroom", tags=["Classroom"])
app.include_router(attendance_router, prefix="/api/attendance", tags=["Attendance"])

# exception handlers.
app.add_exception_handler(SchoolAlreadyExistsError, school_exception_handler)