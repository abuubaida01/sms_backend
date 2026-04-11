from fastapi import FastAPI
from app.account.routers import router as account_router

from app.analytics.routers import router as analytics_router
from strawberry.fastapi import GraphQLRouter
from app.mobile_apis.schemas import schema, get_context

from app.school.routes.school_routes import router as school_router
from app.school.routes.teacher_routes import router as teacher_router
from app.school.routes.admin_routes import router as admin_router

from app.classroom.routers.classroom_routes import router as classroom_router
from app.classroom.routers.student_routes import router as student_router
from app.classroom.routers.attendance_routers import router as attendance_router

from fastapi_pagination import add_pagination

from fastapi.middleware.cors import CORSMiddleware
from decouple import config
from app.db.logging import setup_logging

setup_logging()

app = FastAPI(title="School Management System")

add_pagination(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[config("FRONTEND_URL")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

graphql_mobile_apis = GraphQLRouter(schema, context_getter=get_context)

@app.get("/")
def root():
    return {"message": "Welcome to the E-Commerce API"}

app.include_router(account_router, prefix="/api/account", tags=["Account"])
app.include_router(analytics_router, prefix="/api/analytics", tags=["Analytics"])

app.include_router(school_router, prefix="/api/school", tags=["School"])
app.include_router(teacher_router)
app.include_router(admin_router)

app.include_router(classroom_router, prefix="/api/classroom", tags=["Classroom"])
app.include_router(student_router, prefix="/api/student", tags=["Student"])
app.include_router(attendance_router, prefix="/api/attendance", tags=["Attendance"])

app.include_router(graphql_mobile_apis, prefix="/mobile", tags=['Mobile GraphQL APIs'])


@app.get("/health")
def health_check():
    return {"status": "ok"}
