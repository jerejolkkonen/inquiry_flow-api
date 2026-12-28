from fastapi import FastAPI

from routers.analytics import router as analytics_router
from routers.customers import router as customers_router
from routers.inquiries import router as inquiries_router
from routers.status import router as status_router

app = FastAPI()
app.include_router(customers_router)
app.include_router(inquiries_router)
app.include_router(status_router)
app.include_router(analytics_router)
