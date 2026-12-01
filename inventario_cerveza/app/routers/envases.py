from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app import models
from app.database import get_db
from app.schemas import DevolucionCreate
from app.security import get_current_user_optional, require_api_roles, require_api_user
from app.services import apply_envase_return

router = APIRouter(tags=["Envases Retornables"])


@router.get("/envases", response_class=HTMLResponse, name="envases")
def envases_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.Usuario | None = Depends(get_current_user_optional),
):
    if current_user is None:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    envases_bodega = (
        db.query(func.coalesce(func.sum(models.Producto.envases_retornables), 0)).scalar() or 0
    )
    envases_prestados = (
        db.query(func.coalesce(func.sum(models.Movimiento.envases_pendientes), 0)).scalar() or 0
    )

    pendientes = (
        db.query(
            models.Movimiento.cliente.label("cliente"),
            models.Movimiento.cliente_id.label("cliente_id"),
            models.Movimiento.producto_id.label("producto_id"),
            models.Producto.nombre.label("producto"),
            func.sum(models.Movimiento.envases_entregados).label("entregados"),
            func.sum(models.Movimiento.envases_devuelto).label("devueltos"),
            func.sum(models.Movimiento.envases_pendientes).label("pendientes"),
        )
        .join(models.Producto, models.Producto.id == models.Movimiento.producto_id)
        .filter(models.Movimiento.envases_pendientes > 0)
        .group_by(
            models.Movimiento.cliente,
            models.Movimiento.cliente_id,
            models.Movimiento.producto_id,
            models.Producto.nombre,
        )
        .order_by(models.Movimiento.cliente, models.Producto.nombre)
        .all()
    )

    devoluciones = (
        db.query(models.DevolucionEnvase)
        .options(joinedload(models.DevolucionEnvase.producto), joinedload(models.DevolucionEnvase.usuario))
        .order_by(models.DevolucionEnvase.fecha.desc(), models.DevolucionEnvase.id.desc())
        .limit(15)
        .all()
    )

    return request.app.state.templates.TemplateResponse(
        request=request,
        name="envases.html",
        context={
            "current_user": current_user,
            "envases_bodega": envases_bodega,
            "envases_prestados": envases_prestados,
            "pendientes": pendientes,
            "devoluciones": devoluciones,
        },
    )


@router.get("/api/envases/pendientes")
def listar_envases_pendientes(
    db: Session = Depends(get_db),
    _user: models.Usuario = Depends(require_api_user),
):
    rows = (
        db.query(
            models.Movimiento.cliente.label("cliente"),
            models.Movimiento.cliente_id.label("cliente_id"),
            models.Movimiento.producto_id.label("producto_id"),
            models.Producto.nombre.label("producto"),
            func.sum(models.Movimiento.envases_pendientes).label("cantidad"),
        )
        .join(models.Producto, models.Producto.id == models.Movimiento.producto_id)
        .filter(models.Movimiento.envases_pendientes > 0)
        .group_by(
            models.Movimiento.cliente,
            models.Movimiento.cliente_id,
            models.Movimiento.producto_id,
            models.Producto.nombre,
        )
        .order_by(models.Movimiento.cliente, models.Producto.nombre)
        .all()
    )
    return [
        {
            "cliente": row.cliente,
            "cliente_id": row.cliente_id,
            "producto_id": row.producto_id,
            "producto": row.producto,
            "cantidad": row.cantidad,
        }
        for row in rows
    ]


@router.post("/api/devoluciones")
def registrar_devolucion(
    datos: DevolucionCreate,
    db: Session = Depends(get_db),
    current_user: models.Usuario = Depends(require_api_roles("admin", "almacenero", "vendedor")),
):
    producto = db.get(models.Producto, datos.producto_id)
    if producto is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado.")

    cliente_obj = None
    if datos.cliente_id is not None:
        cliente_obj = db.get(models.Cliente, datos.cliente_id)
        if cliente_obj is None:
            raise HTTPException(status_code=404, detail="Cliente no encontrado.")
    elif not (datos.cliente and datos.cliente.strip()):
        raise HTTPException(status_code=422, detail="El cliente es obligatorio.")

    return apply_envase_return(
        db=db,
        producto=producto,
        cantidad_envases=datos.cantidad_envases,
        observacion=datos.observacion,
        cliente_obj=cliente_obj,
        cliente_nombre=datos.cliente,
        usuario_id=current_user.id,
    )
