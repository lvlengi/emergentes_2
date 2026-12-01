from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session, joinedload

from app import models
from app.database import get_db
from app.schemas import RolOut, UsuarioCreate, UsuarioOut, UsuarioUpdate
from app.security import (
    get_current_user_optional,
    hash_password,
    log_audit,
    require_api_roles,
)

router = APIRouter(tags=["Usuarios y Roles"])


@router.get("/usuarios", response_class=HTMLResponse, name="usuarios")
def usuarios_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.Usuario | None = Depends(get_current_user_optional),
):
    if current_user is None:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    if not current_user.rol or current_user.rol.nombre != "admin":
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

    usuarios = (
        db.query(models.Usuario)
        .options(joinedload(models.Usuario.rol))
        .order_by(models.Usuario.id.asc())
        .all()
    )
    roles = db.query(models.Rol).order_by(models.Rol.id.asc()).all()
    auditorias = (
        db.query(models.AuditoriaAcceso)
        .options(joinedload(models.AuditoriaAcceso.usuario))
        .order_by(models.AuditoriaAcceso.fecha.desc(), models.AuditoriaAcceso.id.desc())
        .limit(20)
        .all()
    )

    return request.app.state.templates.TemplateResponse(
        request=request,
        name="usuarios.html",
        context={
            "current_user": current_user,
            "usuarios": usuarios,
            "roles": roles,
            "auditorias": auditorias,
        },
    )


@router.get("/api/roles", response_model=list[RolOut])
def listar_roles(
    db: Session = Depends(get_db),
    _admin: models.Usuario = Depends(require_api_roles("admin")),
):
    return db.query(models.Rol).order_by(models.Rol.id.asc()).all()


@router.get("/api/usuarios", response_model=list[UsuarioOut])
def listar_usuarios(
    db: Session = Depends(get_db),
    _admin: models.Usuario = Depends(require_api_roles("admin")),
):
    return (
        db.query(models.Usuario)
        .options(joinedload(models.Usuario.rol))
        .order_by(models.Usuario.id.asc())
        .all()
    )


@router.get("/api/usuarios/{usuario_id}", response_model=UsuarioOut)
def obtener_usuario(
    usuario_id: int,
    db: Session = Depends(get_db),
    _admin: models.Usuario = Depends(require_api_roles("admin")),
):
    user = (
        db.query(models.Usuario)
        .options(joinedload(models.Usuario.rol))
        .filter(models.Usuario.id == usuario_id)
        .first()
    )
    if user is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    return user


@router.post("/api/usuarios", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED)
def crear_usuario(
    datos: UsuarioCreate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(require_api_roles("admin")),
):
    if db.query(models.Usuario).filter(models.Usuario.username == datos.username).first():
        raise HTTPException(status_code=409, detail="Ese nombre de usuario ya existe.")
    if db.query(models.Usuario).filter(models.Usuario.email == datos.email).first():
        raise HTTPException(status_code=409, detail="Ese correo ya está registrado.")
    rol = db.get(models.Rol, datos.rol_id)
    if rol is None:
        raise HTTPException(status_code=404, detail="Rol no encontrado.")

    user = models.Usuario(
        username=datos.username,
        nombre_completo=datos.nombre_completo,
        email=datos.email,
        password_hash=hash_password(datos.password),
        rol_id=datos.rol_id,
        activo=datos.activo,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    log_audit(db, admin.id, "CREAR_USUARIO", f"Creó usuario {user.username} ({rol.nombre})")
    return obtener_usuario(user.id, db, admin)


@router.put("/api/usuarios/{usuario_id}", response_model=UsuarioOut)
def actualizar_usuario(
    usuario_id: int,
    datos: UsuarioUpdate,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(require_api_roles("admin")),
):
    user = db.get(models.Usuario, usuario_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    email_dup = (
        db.query(models.Usuario)
        .filter(models.Usuario.email == datos.email, models.Usuario.id != usuario_id)
        .first()
    )
    if email_dup:
        raise HTTPException(status_code=409, detail="Ese correo ya está registrado.")
    rol = db.get(models.Rol, datos.rol_id)
    if rol is None:
        raise HTTPException(status_code=404, detail="Rol no encontrado.")

    user.nombre_completo = datos.nombre_completo
    user.email = datos.email
    user.rol_id = datos.rol_id
    user.activo = datos.activo
    if datos.password and datos.password.strip():
        if len(datos.password.strip()) < 4:
            raise HTTPException(status_code=422, detail="La contraseña debe tener al menos 4 caracteres.")
        user.password_hash = hash_password(datos.password.strip())

    db.commit()
    log_audit(db, admin.id, "EDITAR_USUARIO", f"Actualizó usuario {user.username} ({rol.nombre})")
    return obtener_usuario(user.id, db, admin)


@router.delete("/api/usuarios/{usuario_id}")
def eliminar_usuario(
    usuario_id: int,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(require_api_roles("admin")),
):
    if usuario_id == admin.id:
        raise HTTPException(status_code=409, detail="No puedes eliminar tu propio usuario activo.")
    user = db.get(models.Usuario, usuario_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    username = user.username
    db.delete(user)
    db.commit()
    log_audit(db, admin.id, "ELIMINAR_USUARIO", f"Eliminó usuario {username}")
    return {"message": "Usuario eliminado correctamente."}
