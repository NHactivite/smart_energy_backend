import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()


class Settings:
    # App
    APP_NAME: str = os.getenv("APP_NAME", "Smart Energy Backend")
    APP_ENV: str = os.getenv("APP_ENV", "development")
    APP_PORT: int = int(os.getenv("APP_PORT", 8000))
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    # Database
    MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017")
    DB_NAME: str = os.getenv("DB_NAME", "smart_energyFast")


settings = Settings()