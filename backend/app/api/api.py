from fastapi import APIRouter

from app.api.endpoints import auth, contacts, messages, ml, telegram, users

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["sign in"])
api_router.include_router(users.router, prefix="/users", tags=["account"])
api_router.include_router(telegram.router, prefix="/telegram", tags=["telegram"])
api_router.include_router(messages.router, prefix="/messages", tags=["messages"])
api_router.include_router(contacts.router, prefix="/contacts", tags=["contacts"])
api_router.include_router(ml.router, prefix="/ml", tags=["categories"])
