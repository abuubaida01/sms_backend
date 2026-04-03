import strawberry
from strawberry.types import Info
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import BackgroundTasks
from app.teacher.services import (
    send_token_to_teacher_email_for_verification, 
    verify_teacher_email_verification_token
)
from app.teacher.schemas import SendTokenToSeacher, VerifyToken
from app.mobile_apis.types import UserType, BaseResponse, SendTokenInput, VerifyTokenInput

@strawberry.type
class Mutation:
    @strawberry.mutation
    async def send_token(self, info: Info, input: SendTokenInput) -> UserType:
        session: AsyncSession = info.context.get("session")
        background_tasks: BackgroundTasks = info.context.get("background_tasks")
        
        request_data = SendTokenToSeacher(
            email=input.email,
            school_id=input.school_id,
            password=input.password
        )
        
        user = await send_token_to_teacher_email_for_verification(
            session=session,
            request=request_data,
            background_tasks=background_tasks
        )
        
        return UserType(
            id=user.id,
            email=user.email,
            fullname=user.fullname
        )


    @strawberry.mutation
    async def verify_token(self, info: Info, input: VerifyTokenInput) -> BaseResponse:
        session: AsyncSession = info.context.get("session")
        
        request_data = VerifyToken(
            email=input.email,
            token=input.token
        )
        
        await verify_teacher_email_verification_token(
            session=session,
            request=request_data
        )
        
        return BaseResponse(
            success=True,
            message="Email verified successfully"
        )
