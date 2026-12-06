from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "LegalLens"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    SECRET_KEY: str = "your-secret-key-change-in-production"

    DATABASE_URL: str = "sqlite:///./legallens.db"

    UPLOAD_DIR: str = "./uploads"
    REPORT_DIR: str = "./reports"
    MAX_UPLOAD_SIZE: int = 10485760

    JWT_SECRET_KEY: str = "your-jwt-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_MINUTES: int = 1440

    OCR_ENGINE: str = "easyocr"
    OCR_CONFIDENCE_THRESHOLD: float = 0.7

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()