from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _strip_required(value: str, message: str = "Este campo no puede estar vacío.") -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(message)
    return cleaned


class CategoriaIn(BaseModel):
    nombre: str = Field(min_length=1, max_length=80)
    descripcion: str | None = Field(default=None, max_length=250)

    @field_validator("nombre")
    @classmethod
    def validate_nombre(cls, value: str) -> str:
        return _strip_required(value)


class CategoriaOut(CategoriaIn):
    id: int
    model_config = ConfigDict(from_attributes=True)


class ProveedorIn(BaseModel):
    nombre: str = Field(min_length=1, max_length=150)
    nit: str | None = Field(default=None, max_length=40)
    telefono: str | None = Field(default=None, max_length=40)
    direccion: str | None = Field(default=None, max_length=250)

    @field_validator("nombre")
    @classmethod
    def validate_nombre(cls, value: str) -> str:
        return _strip_required(value)


class ProveedorOut(ProveedorIn):
    id: int
    model_config = ConfigDict(from_attributes=True)


class ProductoBase(BaseModel):
    codigo: str = Field(min_length=1, max_length=50)
    nombre: str = Field(min_length=1, max_length=150)
    marca: str = Field(min_length=1, max_length=100)
    presentacion: str = Field(min_length=1, max_length=120)
    precio_caja: float = Field(ge=0)
    stock_cajas: int = Field(ge=0)
    stock_minimo: int = Field(default=10, ge=0)
    envases_retornables: int = Field(default=0, ge=0)
    unidades_por_caja: int = Field(default=0, ge=0)
    categoria_id: int | None = Field(default=None, gt=0)
    proveedor_id: int | None = Field(default=None, gt=0)

    @field_validator("codigo", "nombre", "marca", "presentacion")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return _strip_required(value)


class ProductoCreate(ProductoBase):
    pass


class ProductoUpdate(ProductoBase):
    pass


class ProductoOut(ProductoBase):
    id: int
    categoria: CategoriaOut | None = None
    proveedor: ProveedorOut | None = None
    model_config = ConfigDict(from_attributes=True)


class ClienteBase(BaseModel):
    codigo: str = Field(min_length=1, max_length=40)
    nombre: str = Field(min_length=1, max_length=150)
    ci_nit: str | None = Field(default=None, max_length=40)
    telefono: str | None = Field(default=None, max_length=40)
    direccion: str | None = Field(default=None, max_length=250)
    tipo_cliente: str = Field(default="Tienda", min_length=1, max_length=50)
    limite_credito: float = Field(default=1000.0, ge=0)
    activo: bool = True

    @field_validator("codigo", "nombre", "tipo_cliente")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return _strip_required(value)


class ClienteCreate(ClienteBase):
    pass


class ClienteUpdate(ClienteBase):
    pass


class ClienteOut(ClienteBase):
    id: int
    creado_en: datetime
    model_config = ConfigDict(from_attributes=True)


class IngresoCreate(BaseModel):
    producto_id: int = Field(gt=0)
    cantidad_cajas: int = Field(gt=0)
    observacion: str | None = Field(default=None, max_length=500)


class MovimientoCreate(IngresoCreate):
    tipo: Literal["ENTRADA", "SALIDA"]


class VentaCreate(BaseModel):
    producto_id: int = Field(gt=0)
    cliente_id: int | None = Field(default=None, gt=0)
    cliente: str | None = Field(default=None, max_length=120)
    cantidad_cajas: int = Field(gt=0)
    monto_pagado: float | None = Field(default=None, ge=0)
    envases_devueltos: int = Field(default=0, ge=0)
    observacion: str | None = Field(default=None, max_length=500)


class DevolucionCreate(BaseModel):
    producto_id: int = Field(gt=0)
    cliente_id: int | None = Field(default=None, gt=0)
    cliente: str | None = Field(default=None, max_length=120)
    cantidad_envases: int = Field(gt=0)
    observacion: str | None = Field(default=None, max_length=500)


class PagoDeudaCreate(BaseModel):
    cliente_id: int = Field(gt=0)
    monto_bs: float = Field(gt=0)
    metodo_pago: Literal["Efectivo", "QR", "Transferencia"] = "Efectivo"
    observacion: str | None = Field(default=None, max_length=500)


class MovimientoOut(BaseModel):
    id: int
    producto_id: int
    cliente_id: int | None
    usuario_id: int | None
    tipo: str
    cantidad_cajas: int
    precio_unitario: float
    total_bs: float
    monto_pagado: float
    saldo_pendiente_bs: float
    estado_pago: str
    observacion: str | None
    cliente: str | None
    envases_entregados: int
    envases_devuelto: int
    envases_pendientes: int
    fecha: datetime
    producto: ProductoOut
    model_config = ConfigDict(from_attributes=True)


class RolOut(BaseModel):
    id: int
    nombre: str
    descripcion: str | None
    model_config = ConfigDict(from_attributes=True)


class UsuarioCreate(BaseModel):
    username: str = Field(min_length=3, max_length=60)
    nombre_completo: str = Field(min_length=2, max_length=150)
    email: str = Field(min_length=5, max_length=150)
    password: str = Field(min_length=4, max_length=100)
    rol_id: int = Field(gt=0)
    activo: bool = True

    @field_validator("username", "nombre_completo", "email")
    @classmethod
    def strip_user_fields(cls, value: str) -> str:
        return _strip_required(value)


class UsuarioUpdate(BaseModel):
    nombre_completo: str = Field(min_length=2, max_length=150)
    email: str = Field(min_length=5, max_length=150)
    rol_id: int = Field(gt=0)
    activo: bool = True
    password: str | None = Field(default=None, max_length=100)

    @field_validator("nombre_completo", "email")
    @classmethod
    def strip_user_fields(cls, value: str) -> str:
        return _strip_required(value)


class UsuarioOut(BaseModel):
    id: int
    username: str
    nombre_completo: str
    email: str
    rol_id: int
    activo: bool
    creado_en: datetime
    rol: RolOut
    model_config = ConfigDict(from_attributes=True)
