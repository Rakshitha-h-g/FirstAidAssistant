import asyncio
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings
from app.routes.chat import router as chat_router
from app.routes.hospitals import router as hospitals_router
from app.services.ollama_client import ollama_client
from app.services.rag import rag_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    await rag_service.connect()
    yield
    await rag_service.close()


app = FastAPI(title="First Aid Assistant API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)
app.include_router(hospitals_router)


@app.get("/health")
async def health():
    ollama_ok = await ollama_client.is_available()
    return {
        "status": "ok",
        "ollama": ollama_ok,
        "model": settings.ollama_model,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
