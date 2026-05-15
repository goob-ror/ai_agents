import os
import sys
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv()

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from core.database.router.settings import router as settings_router
from core.database.router.chat import router as chat_router
from core.database.router.youtube_shorts import router as youtube_shorts_router
from core.database.router.workflow import router as workflow_router

app = FastAPI(title="ContentForge API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(settings_router)
app.include_router(chat_router)
app.include_router(youtube_shorts_router)
app.include_router(workflow_router)


@app.get("/")
def read_root():
    return FileResponse("web/index.html")


@app.get("/favicon.ico")
def favicon():
    return Response(status_code=204)


@app.get("/api/health")
def health_check():
    from core.database.server import Database
    db = Database()
    try:
        db.connect()
        db.close()
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "database": "disconnected", "error": str(e)}


# Static files mount must come last — it acts as a catch-all for /pages/*
app.mount("/pages", StaticFiles(directory="web/pages"), name="pages")


if __name__ == "__main__":
    import uvicorn

    is_production = os.getenv("ENVIRONMENT", "development").lower() == "production"

    if is_production:
        uvicorn.run(
            "web.app:app",
            host="0.0.0.0",
            port=int(os.getenv("PORT", 8000)),
            workers=int(os.getenv("WORKERS", 4)),
            ssl_keyfile=os.getenv("SSL_KEYFILE"),
            ssl_certfile=os.getenv("SSL_CERTFILE"),
        )
    else:
        uvicorn.run("web.app:app", host="127.0.0.1", port=8000, reload=True)
