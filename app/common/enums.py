# common/enums.py
from enum import Enum as PyEnum

class StudentGender(PyEnum):
    male   = "male"
    female = "female"

class AttendanceStatus(PyEnum):
    present = "present"
    absent  = "absent"
    late    = "late"
    excused = "excused"

class UserTypes(PyEnum):
    super_user   = "super_user"
    normal       = "normal"
    school_owner = "school_owner"
    school_admin = "school_admin"
    teacher      = "teacher"
    student      = "student"   # for future portal access