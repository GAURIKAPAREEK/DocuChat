import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Production RAG API"
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    CHROMA_PERSIST_DIR: str = "./chroma_data"
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 64
    MONGODB_URI: str = ""
    MONGODB_DB_NAME: str = "docuchat"

    class Config:
        env_file = ".env"

settings = Settings()