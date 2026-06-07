from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.chat import router as chat_router
from app.api.chat_v2 import router as chat_v2_router
from app.api.upload import router as upload_router

app = FastAPI(
    title="Path Pilot Mentor Backend",
    description="Modular backend for Path Pilot Career Mentor with Google Antigravity Agent and RAG capabilities.",
    version="1.0.0"
)

# Configure CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register api modular routes
app.include_router(chat_router, prefix="/api", tags=["Chat"])
app.include_router(chat_v2_router, prefix="/api/v2", tags=["Chat V2"])
app.include_router(upload_router, prefix="/api", tags=["Document Upload"])

@app.get("/")
def home():
    return {
        "status": "online",
        "message": "Path Pilot Modular Backend is running."
    }