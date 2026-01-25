from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routes import jobs

app = FastAPI(title="My FastAPI App")
app.mount("/media", StaticFiles(directory="/data"), name="media")

origins = [
    "*",
]

app.add_middleware(
    CORSMiddleware,  # ty:ignore[invalid-argument-type]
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
