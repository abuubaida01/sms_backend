from fastapi import HTTPException, status


class SchoolAlreadyExistsError(HTTPException):
    def __init__(self, name: str):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"School '{name}' already exists for this owner"
        )

class NotFoundException(HTTPException):
    def __init__(self, name: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{name} not found"
        )

class PermissionException(HTTPException):
    def __init__(self, detail: str = "You do not have permission"):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)

class ConflictException(HTTPException):
    def __init__(self, detail: str = "Already exists"):
        super().__init__(status_code=status.HTTP_409_CONFLICT, detail=detail)