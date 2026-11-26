

from fastapi import FastAPI

from app.routers.device_router import router as device_router

app = FastAPI(title="Campus Device Service")
app.include_router(device_router)