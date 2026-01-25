from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.core.config import settings
from app.routes import jobs

app = FastAPI(title="My FastAPI App", root_path=settings.API_ROOT_PATH)

# Используем абсолютный путь
MEDIA_DIR = Path("/backend/data/output")

print(f"Mounting media from: {MEDIA_DIR}")
print(f"Directory exists: {MEDIA_DIR.exists()}")
print(f"Files: {list(MEDIA_DIR.iterdir())[:5] if MEDIA_DIR.exists() else 'N/A'}")

app.mount("/media", StaticFiles(directory=str(MEDIA_DIR)), name="media")

origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

routers = [jobs.router]
for router in routers:
    app.include_router(router)
