from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://proof:proof@db:5432/proof"
    redis_url: str = "redis://redis:6379/0"

settings = Settings()