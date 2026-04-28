from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    GROQ_API_KEY: str
    DATABASE_URL: str
    VECTOR_STORE_PATH: str = "./vector_store"
    CHUNK_SIZE: int = 400
    CHUNK_OVERLAP: int = 50
    TOP_K_RESULTS: int = 4
    RELEVANCE_THRESHOLD: float = 0.75

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
