from pydantic import BaseModel


class SchoolBase(BaseModel): 
  name: str 
  location: str

class SchoolCreate(SchoolBase): 
  owner_id: int
