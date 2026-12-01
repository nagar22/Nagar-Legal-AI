
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.routes import router as ask_router


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


app = FastAPI(
    title="Nagar Legal AI",
    description="RAG-based Legal Assistant for Egyptian Laws and Company Documents",
    version="1.0.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(ask_router)


@app.get("/")
def root():
    return {
        "message": "Welcome to Nagar Legal AI",
        "status": "running",
        "docs": "/docs",
    }
