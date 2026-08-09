import os
from dotenv import load_dotenv

load_dotenv()


class Config:

    LOG_PATH = "logs/app.log"

    MEMORY_PATH = "storage/conversations"

    USER_PROFILE_PATH = "storage/user_profile.json"

    VECTOR_STORE_PATH = "storage/vector_store"

    UPLOAD_PATH = "storage/uploads"

    REPORT_PATH = "storage/reports"

    GROQ_API_KEY = os.getenv("GROQ_API_KEY")

    GROQ_MODEL = os.getenv(
        "GROQ_MODEL",
        "llama-3.3-70b-versatile"
    )

    GROQ_VISION_MODEL = os.getenv(
        "GROQ_VISION_MODEL",
        "meta-llama/llama-4-maverick-17b-128e-instruct"
    )


config = Config()
