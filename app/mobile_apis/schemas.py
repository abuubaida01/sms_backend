import strawberry
from app.mobile_apis.queries import Query
from app.mobile_apis.mutations import Mutation
from app.db.config import async_session
from fastapi import Request, BackgroundTasks

async def get_context(request: Request, background_tasks: BackgroundTasks):
    async with async_session() as session:
        return {
            "session": session,
            "request": request,
            "background_tasks": background_tasks
        }

schema = strawberry.Schema(query=Query, mutation=Mutation)
