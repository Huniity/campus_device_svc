

import app
from app.routers.device_router import router as device_router

app.include_router(device_router)