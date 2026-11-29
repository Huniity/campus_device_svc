

import azure.functions as func

from app.routers.device_router import bp as device_blueprint

app = func.FunctionApp()

app.register_functions(device_blueprint)