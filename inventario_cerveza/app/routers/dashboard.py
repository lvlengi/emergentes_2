from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app import models
from app.database import get_db
from app.security import get_current_user_optional
from app.services import get_clients_with_debts

router = APIRouter(tags=["Dashboard"])


@router.get("/", response_class=HTMLResponse, name="dashboard")
def dashboard(
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.Usuario | None = Depends(get_current_user_optional),
):
    if current_user is None:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    total_productos = db.query(func.count(models.Producto.id)).scalar() or 0
    total_cajas = db.query(func.coalesce(func.sum(models.Producto.stock_cajas), 0)).scalar()
    stock_critico = (
        db.query(func.count(models.Producto.id))
        .filter(models.Producto.stock_cajas <= models.Producto.stock_minimo)
        .scalar()
        or 0
    )
    total_envases_pendientes = (
        db.query(func.coalesce(func.sum(models.Movimiento.envases_pendientes), 0)).scalar() or 0
    )
    total_deuda_dinero_bs = round(
        float(
            db.query(func.coalesce(func.sum(models.Movimiento.saldo_pendiente_bs), 0.0)).scalar()
            or 0.0
        ),
        2,
    )
    total_clientes = db.query(func.count(models.Cliente.id)).scalar() or 0

    clientes_deuda = [
        c
        for c in get_clients_with_debts(db)
        if c["deuda_dinero_bs"] > 0 or c["deuda_envases"] > 0
    ]

    envases_pendientes = (
        db.query(
            models.Movimiento.cliente.label("cliente"),
            models.Producto.nombre.label("producto"),
            func.sum(models.Movimiento.envases_pendientes).label("cantidad"),
        )
        .join(models.Producto, models.Producto.id == models.Movimiento.producto_id)
        .filter(models.Movimiento.envases_pendientes > 0)
        .group_by(models.Movimiento.cliente, models.Producto.nombre)
        .order_by(models.Movimiento.cliente, models.Producto.nombre)
        .all()
    )
    movimientos = (
        db.query(models.Movimiento)
        .options(joinedload(models.Movimiento.producto), joinedload(models.Movimiento.usuario))
        .order_by(models.Movimiento.fecha.desc(), models.Movimiento.id.desc())
        .limit(6)
        .all()
    )
    devoluciones = (
        db.query(models.DevolucionEnvase)
        .options(joinedload(models.DevolucionEnvase.producto))
        .order_by(models.DevolucionEnvase.fecha.desc(), models.DevolucionEnvase.id.desc())
        .limit(5)
        .all()
    )

    return request.app.state.templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "current_user": current_user,
            "total_productos": total_productos,
            "total_cajas": total_cajas,
            "stock_critico": stock_critico,
            "total_envases_pendientes": total_envases_pendientes,
            "total_deuda_dinero_bs": total_deuda_dinero_bs,
            "total_clientes": total_clientes,
            "clientes_deuda": clientes_deuda,
            "envases_pendientes": envases_pendientes,
            "movimientos": movimientos,
            "devoluciones": devoluciones,
        },
    )
