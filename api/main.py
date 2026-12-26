from fastapi import FastAPI
from .documents import router
from .search_api import router as search
from .agent import attach_agent
from .web_api import router as web
 
app = FastAPI(title="Document AI")
app.include_router(router)
app.include_router(search)
app.include_router(web)
attach_agent(app)
 
#  health check endpoint for the service
@app.get("/health")
def health():
    return {"status": "ok"}
