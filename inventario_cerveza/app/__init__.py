from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import BASE_DIR
from app.database import Base, engine
from app.routers import auth, clientes, dashboard, envases, movimientos, productos, usuarios
from app.seed import migrate_schema, seed_initial_data


def create_app(*, init_db: bool = True) -> FastAPI:
    """Application Factory para construir y configurar la aplicación FastAPI."""
    application = FastAPI(
        title="Inventario de Agencia de Cerveza",
        description="Sistema de gestión de inventario, envases retornables, clientes y deudas con roles.",
        version="2.0.0",
    )

    if init_db:
        Base.metadata.create_all(bind=engine)
        migrate_schema()
        seed_initial_data()

    application.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
    application.state.templates = Jinja2Templates(directory=BASE_DIR / "templates")

    for router_module in (
        auth.router,
        dashboard.router,
        productos.router,
        clientes.router,
        movimientos.router,
        envases.router,
        usuarios.router,
    ):
        application.include_router(router_module)

    return application
