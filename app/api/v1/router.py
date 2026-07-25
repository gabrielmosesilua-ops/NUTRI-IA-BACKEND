from fastapi import APIRouter

from app.api.v1.routes import auth, chat, dashboard, foods, meal_analysis, meals, profile, water_logs, weight_logs

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(weight_logs.router)
api_router.include_router(meals.router)
api_router.include_router(water_logs.router)
api_router.include_router(dashboard.router)
api_router.include_router(foods.router)
api_router.include_router(meal_analysis.router)
api_router.include_router(chat.router)
