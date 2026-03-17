from fastapi import Request, status
from fastapi.responses import JSONResponse

class DomainError(Exception):
    """Base class for all domain-related errors."""
    pass

class SchoolAlreadyExistsError(DomainError):
    def __init__(self, name: str):
        self.name = name
        self.message = f"School with name {name} already exists."

async def school_exception_handler(request: Request, exc: SchoolAlreadyExistsError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": exc.message},
    )