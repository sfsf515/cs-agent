"""Aggregate API routers by convention.

Each route module must expose `router: APIRouter`. Missing modules are skipped
so parallel workstreams never break startup for each other.
"""

from importlib import import_module

from fastapi import APIRouter

ROUTE_MODULES = (
    "app.api.routes_chat",
    "app.api.routes_ticket",
    "app.api.routes_eval",
    "app.api.routes_admin",
)

api_router = APIRouter(prefix="/api")

for _name in ROUTE_MODULES:
    try:
        _mod = import_module(_name)
    except ImportError:
        continue
    api_router.include_router(_mod.router)