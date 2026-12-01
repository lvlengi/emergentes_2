from urllib.parse import parse_qs

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session, joinedload

from app import models
from app.config import SESSION_COOKIE_NAME, SESSION_MAX_AGE_SECONDS
from app.database import get_db
from app.security import (
    create_session_token,
    get_current_user_optional,
    hash_password,
    log_audit,
    verify_password,
)

router = APIRouter(tags=["Autenticación"])


@router.get("/login", response_class=HTMLResponse, name="login_page")
def login_page(
    request: Request,
    user: models.Usuario | None = Depends(get_current_user_optional),
):
    if user is not None:
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    return request.app.state.templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": None, "registered": request.query_params.get("registered") == "1"},
    )


@router.post("/login", response_class=HTMLResponse)
async def login_submit(
    request: Request,
    db: Session = Depends(get_db),
):
    raw_body = (await request.body()).decode("utf-8")
    parsed = parse_qs(raw_body)
    clean_user = (parsed.get("username", [""])[0]).strip()
    password = parsed.get("password", [""])[0]
    user = (
        db.query(models.Usuario)
        .options(joinedload(models.Usuario.rol))
        .filter(models.Usuario.username == clean_user)
        .first()
    )
    if user is None or not verify_password(password, user.password_hash):
        return request.app.state.templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": "Usuario o contraseña incorrectos.", "registered": False},
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    if not user.activo:
        return request.app.state.templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": "Tu cuenta está desactivada. Contacta al administrador.", "registered": False},
            status_code=status.HTTP_403_FORBIDDEN,
        )

    log_audit(db, user.id, "LOGIN", f"Inicio de sesión ({user.rol.nombre})")
    token = create_session_token(user.id)
    response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        samesite="lax",
    )
    return response


@router.get("/registro", response_class=HTMLResponse, name="register_page")
def register_page(
    request: Request,
    db: Session = Depends(get_db),
    user: models.Usuario | None = Depends(get_current_user_optional),
):
    if user is not None:
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    roles = db.query(models.Rol).order_by(models.Rol.id.asc()).all()
    return request.app.state.templates.TemplateResponse(
        request=request,
        name="registro.html",
        context={"roles": roles, "error": None, "form": {}},
    )


@router.post("/registro", response_class=HTMLResponse)
async def register_submit(
    request: Request,
    db: Session = Depends(get_db),
):
    raw_body = (await request.body()).decode("utf-8")
    parsed = parse_qs(raw_body)
    username = parsed.get("username", [""])[0]
    nombre_completo = parsed.get("nombre_completo", [""])[0]
    email = parsed.get("email", [""])[0]
    password = parsed.get("password", [""])[0]
    confirm_password = parsed.get("confirm_password", [""])[0]
    try:
        rol_id = int(parsed.get("rol_id", ["0"])[0])
    except ValueError:
        rol_id = 0
    roles = db.query(models.Rol).order_by(models.Rol.id.asc()).all()
    form_data = {
        "username": username.strip(),
        "nombre_completo": nombre_completo.strip(),
        "email": email.strip(),
        "rol_id": rol_id,
    }

    def _render_error(msg: str, code: int = 400):
        return request.app.state.templates.TemplateResponse(
            request=request,
            name="registro.html",
            context={"roles": roles, "error": msg, "form": form_data},
            status_code=code,
        )

    if len(form_data["username"]) < 3:
        return _render_error("El nombre de usuario debe tener al menos 3 caracteres.")
    if len(password) < 4:
        return _render_error("La contraseña debe tener al menos 4 caracteres.")
    if password != confirm_password:
        return _render_error("Las contraseñas no coinciden.")

    rol = db.get(models.Rol, rol_id)
    if rol is None:
        return _render_error("El rol seleccionado no es válido.")

    if db.query(models.Usuario).filter(models.Usuario.username == form_data["username"]).first():
        return _render_error("El nombre de usuario ya está registrado.", 409)
    if db.query(models.Usuario).filter(models.Usuario.email == form_data["email"]).first():
        return _render_error("El correo electrónico ya está registrado.", 409)

    nuevo_usuario = models.Usuario(
        username=form_data["username"],
        nombre_completo=form_data["nombre_completo"],
        email=form_data["email"],
        password_hash=hash_password(password),
        rol_id=rol.id,
        activo=True,
    )
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    log_audit(db, nuevo_usuario.id, "REGISTRO", f"Registro de usuario con rol {rol.nombre}")

    return RedirectResponse(url="/login?registered=1", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/logout", name="logout")
def logout(
    request: Request,
    user: models.Usuario | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    if user is not None:
        log_audit(db, user.id, "LOGOUT", "Cierre de sesión")
    response = RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response
