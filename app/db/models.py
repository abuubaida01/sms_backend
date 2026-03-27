from app.school import models as school_models
from app.account import models as account_models
from app.teacher import models as teacher_models
from app.classroom import models as classroom_models
from app.student import models as student_models
from app.attendance import models as attendance_models

from app.db.base import Base
Base.registry.configure()