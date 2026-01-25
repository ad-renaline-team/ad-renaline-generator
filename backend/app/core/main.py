from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.routes import jobs


app = FastAPI(title="My FastAPI App", root_path=settings.API_ROOT_PATH)
app.mount("/media", StaticFiles(directory=str(settings.OUTPUT_IMAGES_DIR)), name="media")

origins = [
    "*",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


routers = [
    jobs.router,
]

for router in routers:
    app.include_router(router)
