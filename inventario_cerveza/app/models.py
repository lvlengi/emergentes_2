from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


class Rol(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(40), unique=True, nullable=False, index=True)
    descripcion = Column(String(200), nullable=True)

    usuarios = relationship("Usuario", back_populates="rol")


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(60), unique=True, nullable=False, index=True)
    nombre_completo = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(256), nullable=False)
    rol_id = Column(Integer, ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False, index=True)
    activo = Column(Boolean, nullable=False, default=True)
    creado_en = Column(DateTime, nullable=False, default=datetime.now)

    rol = relationship("Rol", back_populates="usuarios")
    movimientos = relationship("Movimiento", back_populates="usuario")
    devoluciones = relationship("DevolucionEnvase", back_populates="usuario")
    pagos = relationship("PagoDeuda", back_populates="usuario")
    auditorias = relationship("AuditoriaAcceso", back_populates="usuario", cascade="all, delete-orphan")


class Categoria(Base):
    __tablename__ = "categorias"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(80), unique=True, nullable=False, index=True)
    descripcion = Column(String(250), nullable=True)

    productos = relationship("Producto", back_populates="categoria")


class Proveedor(Base):
    __tablename__ = "proveedores"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(150), unique=True, nullable=False, index=True)
    nit = Column(String(40), nullable=True)
    telefono = Column(String(40), nullable=True)
    direccion = Column(String(250), nullable=True)

    productos = relationship("Producto", back_populates="proveedor")


class Producto(Base):
    __tablename__ = "productos"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(50), unique=True, nullable=False, index=True)
    nombre = Column(String(150), nullable=False)
    marca = Column(String(100), nullable=False)
    presentacion = Column(String(120), nullable=False)
    precio_caja = Column(Float, nullable=False)
    stock_cajas = Column(Integer, nullable=False, default=0)
    stock_minimo = Column(Integer, nullable=False, default=10)
    envases_retornables = Column(Integer, nullable=False, default=0)
    unidades_por_caja = Column(Integer, nullable=False, default=0)
    categoria_id = Column(Integer, ForeignKey("categorias.id", ondelete="SET NULL"), nullable=True, index=True)
    proveedor_id = Column(Integer, ForeignKey("proveedores.id", ondelete="SET NULL"), nullable=True, index=True)

    categoria = relationship("Categoria", back_populates="productos")
    proveedor = relationship("Proveedor", back_populates="productos")
    movimientos = relationship(
        "Movimiento",
        back_populates="producto",
        cascade="all, delete-orphan",
    )
    devoluciones = relationship(
        "DevolucionEnvase",
        back_populates="producto",
        cascade="all, delete-orphan",
    )


class Cliente(Base):
    __tablename__ = "clientes"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(40), unique=True, nullable=False, index=True)
    nombre = Column(String(150), nullable=False, index=True)
    ci_nit = Column(String(40), nullable=True)
    telefono = Column(String(40), nullable=True)
    direccion = Column(String(250), nullable=True)
    tipo_cliente = Column(String(50), nullable=False, default="Tienda")
    limite_credito = Column(Float, nullable=False, default=1000.0)
    activo = Column(Boolean, nullable=False, default=True)
    creado_en = Column(DateTime, nullable=False, default=datetime.now)

    movimientos = relationship("Movimiento", back_populates="cliente_rel")
    devoluciones = relationship("DevolucionEnvase", back_populates="cliente_rel")
    pagos = relationship("PagoDeuda", back_populates="cliente_rel", cascade="all, delete-orphan")


class Movimiento(Base):
    __tablename__ = "movimientos"

    id = Column(Integer, primary_key=True, index=True)
    producto_id = Column(
        Integer, ForeignKey("productos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    cliente_id = Column(
        Integer, ForeignKey("clientes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    usuario_id = Column(
        Integer, ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True
    )
    tipo = Column(String(10), nullable=False)
    cantidad_cajas = Column(Integer, nullable=False)
    precio_unitario = Column(Float, nullable=False, default=0.0)
    total_bs = Column(Float, nullable=False, default=0.0)
    monto_pagado = Column(Float, nullable=False, default=0.0)
    saldo_pendiente_bs = Column(Float, nullable=False, default=0.0)
    estado_pago = Column(String(20), nullable=False, default="PAGADO")
    observacion = Column(String(500), nullable=True)
    cliente = Column(String(120), nullable=True)
    envases_entregados = Column(Integer, nullable=False, default=0)
    envases_devuelto = Column(Integer, nullable=False, default=0)
    envases_pendientes = Column(Integer, nullable=False, default=0)
    fecha = Column(DateTime, nullable=False, default=datetime.now)

    producto = relationship("Producto", back_populates="movimientos")
    cliente_rel = relationship("Cliente", back_populates="movimientos")
    usuario = relationship("Usuario", back_populates="movimientos")
    pagos = relationship("PagoDeuda", back_populates="movimiento")


class DevolucionEnvase(Base):
    __tablename__ = "devoluciones_envases"

    id = Column(Integer, primary_key=True, index=True)
    producto_id = Column(
        Integer, ForeignKey("productos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    cliente_id = Column(
        Integer, ForeignKey("clientes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    usuario_id = Column(
        Integer, ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True
    )
    cliente = Column(String(120), nullable=False)
    cantidad_envases = Column(Integer, nullable=False)
    observacion = Column(String(500), nullable=True)
    fecha = Column(DateTime, nullable=False, default=datetime.now)

    producto = relationship("Producto", back_populates="devoluciones")
    cliente_rel = relationship("Cliente", back_populates="devoluciones")
    usuario = relationship("Usuario", back_populates="devoluciones")


class PagoDeuda(Base):
    __tablename__ = "pagos_deuda"

    id = Column(Integer, primary_key=True, index=True)
    cliente_id = Column(
        Integer, ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    movimiento_id = Column(
        Integer, ForeignKey("movimientos.id", ondelete="SET NULL"), nullable=True, index=True
    )
    usuario_id = Column(
        Integer, ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True
    )
    monto_bs = Column(Float, nullable=False)
    metodo_pago = Column(String(40), nullable=False, default="Efectivo")
    observacion = Column(String(500), nullable=True)
    fecha = Column(DateTime, nullable=False, default=datetime.now)

    cliente_rel = relationship("Cliente", back_populates="pagos")
    movimiento = relationship("Movimiento", back_populates="pagos")
    usuario = relationship("Usuario", back_populates="pagos")


class AuditoriaAcceso(Base):
    __tablename__ = "auditoria_accesos"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(
        Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True
    )
    accion = Column(String(80), nullable=False)
    detalle = Column(String(300), nullable=True)
    fecha = Column(DateTime, nullable=False, default=datetime.now)

    usuario = relationship("Usuario", back_populates="auditorias")
