"""AWS Lambda entry point: Mangum adapts FastAPI (ASGI) to Lambda events,
including Function URL events. The dashboard and API share one origin,
so the frontend's relative /check, /benchmark and /telemetry calls work
unchanged behind the Function URL.
"""
from mangum import Mangum

from .main import app

handler = Mangum(app, lifespan="off")
