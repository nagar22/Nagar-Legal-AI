import os
from dotenv import load_dotenv

# Project Directories
BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))
    )
)

# Load Environment Variables
load_dotenv(os.path.join(BASE_DIR, ".env"))

# LLM Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "ollama")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL")

CHAT_MODEL = os.getenv("OPENAI_MODEL")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL")

# Validate Configuration
if not OPENAI_BASE_URL:
    raise RuntimeError("OPENAI_BASE_URL is not set.")

if not CHAT_MODEL:
    raise RuntimeError("OPENAI_MODEL is not set.")

if not EMBEDDING_MODEL:
    raise RuntimeError("EMBEDDING_MODEL is not set.")

OPENAI_API_BASE = OPENAI_BASE_URL
OPENAI_MODEL = CHAT_MODEL

# API Configuration
REQUEST_TIMEOUT_SECONDS = 120
REQUEST_TIMEOUT = REQUEST_TIMEOUT_SECONDS
MAX_QUESTION_CHARS = 2000

# RAG Configuration
TOP_K = 5
CHUNK_SIZE_TOKENS = 1000
CHUNK_OVERLAP_TOKENS = 150
COMPANY_KB_SCOPE = "company_kb"

# Supported Documents
SUPPORTED_DOC_EXTENSIONS = (
    ".pdf",
    ".txt",
    ".md",
    ".docx",
    ".html",
    ".htm"
)

# Data Directories
DATA_DIR = os.path.join(BASE_DIR, "data")

LAWS_DIR = os.path.join(DATA_DIR, "laws")
DOCUMENTS_DIR = os.path.join(DATA_DIR, "documents")
CHROMA_DB = os.path.join(DATA_DIR, "chroma_db")

COLLECTION_NAME = "egyptian_law_docs"

# Create Directories
os.makedirs(LAWS_DIR, exist_ok=True)
os.makedirs(DOCUMENTS_DIR, exist_ok=True)
os.makedirs(CHROMA_DB, exist_ok=True)