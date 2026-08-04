from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import copilot, learning

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(learning.router)
app.include_router(copilot.router)


@app.get("/")
def read_root():
    return {"Hello": "World"}
