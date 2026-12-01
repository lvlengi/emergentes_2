import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent

SECRET_KEY = os.environ.get("INVENTARIO_SECRET_KEY", "cerveceria-agencia-secret-key-2026-dev")
SESSION_COOKIE_NAME = "inventario_session"
SESSION_MAX_AGE_SECONDS = 60 * 60 * 8  # 8 horas
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{PROJECT_DIR / 'inventario.db'}")
