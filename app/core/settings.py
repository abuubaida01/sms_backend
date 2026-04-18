from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from decouple import config

class Settings(BaseSettings):
    # Database
    DB_USER: str = config("DB_USER")
    DB_PASS: str = config("DB_PASS")
    DB_NAME: str = config("DB_NAME")
    DB_PORT: int = config("DB_PORT", default=5432, cast=int) 
    DB_HOST: str = config("DB_HOST")
    DEBUG: bool = config('DEBUG').lower() == 'true'

    # Email
    EMAIL_HOST_USER: str = config("EMAIL_HOST_USER")
    EMAIL_HOST_PASSWORD: str = config("EMAIL_HOST_PASSWORD")
    EMAIL_PORT: int = config("EMAIL_PORT", default=587, cast=int)
    EMAIL_HOST: str = config("EMAIL_HOST")
    EMAIL_FROM: str = config("EMAIL_FROM")
    
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_TIME_MIN: int = 5
    JWT_REFRESH_TOKEN_TIME_DAY: int = 7

        
    EMAIL_VERIFICATION_TOKEN_TIME_HOUR: int = 10
    EMAIL_PASSWORD_RESET_TOKEN_TIME_HOUR: int = 20

    FRONTEND_URL: str = 'http://localhost:3000'

    SECRET_KEY: str = "sfsadlfjsadjfl2342304sdfjalsfjd"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()