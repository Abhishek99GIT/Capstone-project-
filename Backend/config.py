import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SCOPUS_API_KEY = os.getenv("SCOPUS_API_KEY")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = "gemini-1.5-flash"  # Updated for 2025 stability
    CACHE_DB = "cache.db"
    RATE_LIMIT = "4/minute"  # per IP
    GITAM_BASE = "https://www.gitam.edu/faculty"
    TIMEOUT = 10