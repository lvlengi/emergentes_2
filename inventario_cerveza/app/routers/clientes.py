from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app import models
from app.database import get_db
from app.schemas import ClienteCreate, ClienteOut, ClienteUpdate, PagoDeudaCreate
from app.security import get_current_user_optional, require_api_roles, require_api_user
from app.services import apply_debt_payment, get_clients_with_debts

router = APIRouter(tags=["Clientes y Deudas"])


@router.get("/clientes", response_class=HTMLResponse, name="clientes")
def clientes_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.Usuario | None = Depends(get_current_user_optional),
):
    if current_user is None:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    clientes = get_clients_with_debts(db)
    total_clientes = len(clientes)
    clientes_con_deuda_dinero = sum(1 for c in clientes if c["deuda_dinero_bs"] > 0)
    clientes_con_deuda_envases = sum(1 for c in clientes if c["deuda_envases"] > 0)
    total_por_cobrar = round(sum(c["deuda_dinero_bs"] for c in clientes), 2)
    total_envases_prestados = sum(c["deuda_envases"] for c in clientes)

    ultimos_pagos = (
        db.query(models.PagoDeuda)
        .options(joinedload(models.PagoDeuda.cliente_rel), joinedload(models.PagoDeuda.usuario))
        .order_by(models.PagoDeuda.fecha.desc(), models.PagoDeuda.id.desc())
        .limit(10)
        .all()
    )

    return request.app.state.templates.TemplateResponse(
        request=request,
        name="clientes.html",
        context={
            "current_user": current_user,
            "clientes": clientes,
            "total_clientes": total_clientes,
            "clientes_con_deuda_dinero": clientes_con_deuda_dinero,
            "clientes_con_deuda_envases": clientes_con_deuda_envases,
            "total_por_cobrar": total_por_cobrar,
            "total_envases_prestados": total_envases_prestados,
            "ultimos_pagos": ultimos_pagos,
        },
    )


@router.get("/api/clientes")
def listar_clientes(
    db: Session = Depends(get_db),
    _user: models.Usuario = Depends(require_api_user),
):
    return get_clients_with_debts(db)


@router.get("/api/clientes/{cliente_id}", response_model=ClienteOut)
def obtener_cliente(
    cliente_id: int,
    db: Session = Depends(get_db),
    _user: models.Usuario = Depends(require_api_user),
):
    cliente = db.get(models.Cliente, cliente_id)
    if cliente is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado.")
    return cliente


@router.get("/api/clientes/{cliente_id}/estado-cuenta")
def estado_cuenta_cliente(
    cliente_id: int,
    db: Session = Depends(get_db),
    _user: models.Usuario = Depends(require_api_user),
):
    cliente = db.get(models.Cliente, cliente_id)
    if cliente is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado.")

    ventas = (
        db.query(models.Movimiento)
        .options(joinedload(models.Movimiento.producto))
        .filter(models.Movimiento.cliente_id == cliente_id, models.Movimiento.tipo == "SALIDA")
        .order_by(models.Movimiento.fecha.desc(), models.Movimiento.id.desc())
        .all()
    )
    pagos = (
        db.query(models.PagoDeuda)
        .filter(models.PagoDeuda.cliente_id == cliente_id)
        .order_by(models.PagoDeuda.fecha.desc(), models.PagoDeuda.id.desc())
        .all()
    )
    deuda_dinero = round(sum(float(v.saldo_pendiente_bs) for v in ventas), 2)
    deuda_envases = sum(int(v.envases_pendientes) for v in ventas)

    return {
        "cliente": {
            "id": cliente.id,
            "codigo": cliente.codigo,
            "nombre": cliente.nombre,
            "telefono": cliente.telefono,
            "tipo_cliente": cliente.tipo_cliente,
            "limite_credito": cliente.limite_credito,
        },
        "deuda_dinero_bs": deuda_dinero,
        "deuda_envases": deuda_envases,
        "ventas": [
            {
                "id": v.id,
                "fecha": v.fecha.strftime("%d/%m/%Y %H:%M"),
                "producto": v.producto.nombre,
                "producto_id": v.producto_id,
                "cantidad_cajas": v.cantidad_cajas,
                "total_bs": v.total_bs,
                "monto_pagado": v.monto_pagado,
                "saldo_pendiente_bs": v.saldo_pendiente_bs,
                "estado_pago": v.estado_pago,
                "envases_pendientes": v.envases_pendientes,
            }
            for v in ventas
        ],
        "pagos": [
            {
                "id": p.id,
                "fecha": p.fecha.strftime("%d/%m/%Y %H:%M"),
                "monto_bs": p.monto_bs,
                "metodo_pago": p.metodo_pago,
                "observacion": p.observacion,
            }
            for p in pagos
        ],
    }


@router.post("/api/clientes", response_model=ClienteOut, status_code=status.HTTP_201_CREATED)
def crear_cliente(
    datos: ClienteCreate,
    db: Session = Depends(get_db),
    _user: models.Usuario = Depends(require_api_roles("admin", "vendedor")),
):
    if db.query(models.Cliente).filter(models.Cliente.codigo == datos.codigo).first():
        raise HTTPException(status_code=409, detail="Ya existe un cliente con ese código.")
    cliente = models.Cliente(**datos.model_dump())
    db.add(cliente)
    try:
        db.commit()
        db.refresh(cliente)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="No se pudo registrar el cliente.") from exc
    return cliente


@router.put("/api/clientes/{cliente_id}", response_model=ClienteOut)
def actualizar_cliente(
    cliente_id: int,
    datos: ClienteUpdate,
    db: Session = Depends(get_db),
    _user: models.Usuario = Depends(require_api_roles("admin", "vendedor")),
):
    cliente = db.get(models.Cliente, cliente_id)
    if cliente is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado.")
    codigo_existente = (
        db.query(models.Cliente)
        .filter(models.Cliente.codigo == datos.codigo, models.Cliente.id != cliente_id)
        .first()
    )
    if codigo_existente:
        raise HTTPException(status_code=409, detail="Ya existe un cliente con ese código.")
    for campo, valor in datos.model_dump().items():
        setattr(cliente, campo, valor)
    db.commit()
    db.refresh(cliente)
    return cliente


@router.delete("/api/clientes/{cliente_id}")
def eliminar_cliente(
    cliente_id: int,
    db: Session = Depends(get_db),
    _user: models.Usuario = Depends(require_api_roles("admin")),
):
    cliente = db.get(models.Cliente, cliente_id)
    if cliente is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado.")

    has_debt = (
        db.query(models.Movimiento)
        .filter(
            models.Movimiento.cliente_id == cliente_id,
            (models.Movimiento.saldo_pendiente_bs > 0) | (models.Movimiento.envases_pendientes > 0),
        )
        .first()
    )
    if has_debt:
        raise HTTPException(
            status_code=409,
            detail="No se puede eliminar: el cliente tiene deuda de dinero o envases pendientes.",
        )

    db.delete(cliente)
    db.commit()
    return {"message": "Cliente eliminado correctamente."}


@router.post("/api/pagos", status_code=status.HTTP_201_CREATED)
def registrar_pago_deuda(
    datos: PagoDeudaCreate,
    db: Session = Depends(get_db),
    current_user: models.Usuario = Depends(require_api_roles("admin", "vendedor")),
):
    cliente = db.get(models.Cliente, datos.cliente_id)
    if cliente is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado.")
    return apply_debt_payment(
        db=db,
        cliente=cliente,
        monto_bs=datos.monto_bs,
        metodo_pago=datos.metodo_pago,
        observacion=datos.observacion,
        usuario_id=current_user.id,
    )
