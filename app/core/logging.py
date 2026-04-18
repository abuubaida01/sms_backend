import logging
import sys
from app.core.settings import settings

print("\n *** DEBUG", settings.DEBUG)

def setup_logging():
    level = logging.DEBUG if settings.DEBUG else logging.INFO

    # ✅ Don't use basicConfig — it adds a root handler that duplicates everything
    root = logging.getLogger()
    root.setLevel(level)

    # Clear any existing handlers first
    root.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter("%(levelname)-8s  %(name)s  %(message)s"))
    root.addHandler(handler)

    # Silence noisy loggers
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)

    # ✅ This stops the duplicate uvicorn lines
    logging.getLogger("uvicorn").propagate = False
    logging.getLogger("uvicorn.error").propagate = False
    logging.getLogger("uvicorn.access").propagate = False

    logging.getLogger("watchfiles").setLevel(logging.WARNING) 
    logging.getLogger("httpx").setLevel(logging.WARNING)
