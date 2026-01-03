from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import jobs


app = FastAPI(title="My FastAPI App")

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