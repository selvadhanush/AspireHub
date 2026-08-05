from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import init_db
from app.exceptions import register_exception_handlers
from app.logging import RequestLoggingMiddleware
from app.routers import auth, copilot, learning, sessions


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggingMiddleware)

register_exception_handlers(app)

app.include_router(learning.router)
app.include_router(copilot.router)
app.include_router(auth.router)
app.include_router(sessions.router)


@app.get("/")
def read_root():
    return {"Hello": "World"}
