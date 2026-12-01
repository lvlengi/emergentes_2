from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app import models
from app.database import SessionLocal, engine
from app.security import hash_password


def migrate_schema() -> None:
    additions = {
        "productos": {
            "unidades_por_caja": "INTEGER NOT NULL DEFAULT 0",
            "categoria_id": "INTEGER REFERENCES categorias(id) ON DELETE SET NULL",
            "proveedor_id": "INTEGER REFERENCES proveedores(id) ON DELETE SET NULL",
        },
        "movimientos": {
            "cliente": "VARCHAR(120)",
            "cliente_id": "INTEGER REFERENCES clientes(id) ON DELETE SET NULL",
            "usuario_id": "INTEGER REFERENCES usuarios(id) ON DELETE SET NULL",
            "precio_unitario": "FLOAT NOT NULL DEFAULT 0.0",
            "total_bs": "FLOAT NOT NULL DEFAULT 0.0",
            "monto_pagado": "FLOAT NOT NULL DEFAULT 0.0",
            "saldo_pendiente_bs": "FLOAT NOT NULL DEFAULT 0.0",
            "estado_pago": "VARCHAR(20) NOT NULL DEFAULT 'PAGADO'",
            "envases_entregados": "INTEGER NOT NULL DEFAULT 0",
            "envases_devuelto": "INTEGER NOT NULL DEFAULT 0",
            "envases_pendientes": "INTEGER NOT NULL DEFAULT 0",
        },
        "devoluciones_envases": {
            "cliente_id": "INTEGER REFERENCES clientes(id) ON DELETE SET NULL",
            "usuario_id": "INTEGER REFERENCES usuarios(id) ON DELETE SET NULL",
        },
    }
    with engine.begin() as connection:
        inspector = inspect(connection)
        existing_tables = set(inspector.get_table_names())
        for table_name, columns in additions.items():
            if table_name not in existing_tables:
                continue
            existing_columns = {column["name"] for column in inspector.get_columns(table_name)}
            for column_name, definition in columns.items():
                if column_name not in existing_columns:
                    connection.execute(
                        text(
                            f"ALTER TABLE {table_name} "
                            f"ADD COLUMN {column_name} {definition}"
                        )
                    )


def seed_initial_data(db: Session | None = None) -> None:
    own_session = db is None
    if db is None:
        db = SessionLocal()
    try:
        roles_data = [
            ("admin", "Administrador con acceso completo al sistema, usuarios y reportes"),
            ("almacenero", "Encargado de inventario, ingresos de stock y control de envases"),
            ("vendedor", "Encargado de ventas, clientes, cobros de deudas y devoluciones"),
        ]
        role_map: dict[str, models.Rol] = {}
        for nombre, descripcion in roles_data:
            rol = db.query(models.Rol).filter(models.Rol.nombre == nombre).first()
            if rol is None:
                rol = models.Rol(nombre=nombre, descripcion=descripcion)
                db.add(rol)
                db.flush()
            role_map[nombre] = rol

        if db.query(models.Usuario).count() == 0:
            default_users = [
                ("admin", "Administrador General", "admin@agenciacerveza.local", "admin123", "admin"),
                ("almacenero", "Encargado de Almacén", "almacen@agenciacerveza.local", "almacenero123", "almacenero"),
                ("vendedor", "Vendedor de Agencia", "ventas@agenciacerveza.local", "vendedor123", "vendedor"),
            ]
            for username, nombre_completo, email, password, role_key in default_users:
                db.add(
                    models.Usuario(
                        username=username,
                        nombre_completo=nombre_completo,
                        email=email,
                        password_hash=hash_password(password),
                        rol_id=role_map[role_key].id,
                        activo=True,
                    )
                )

        if db.query(models.Categoria).count() == 0:
            for nombre, desc in [
                ("Pilsener", "Cerveza rubia clásica de consumo masivo"),
                ("Negra / Bock", "Cerveza oscura con mayor cuerpo y malta tostada"),
                ("Lager / Especial", "Cervezas suaves y presentaciones especiales"),
                ("Sin Alcohol / Malta", "Bebidas de malta y opciones sin alcohol"),
            ]:
                db.add(models.Categoria(nombre=nombre, descripcion=desc))

        if db.query(models.Proveedor).count() == 0:
            for nombre, nit, tel, dir_ in [
                ("Cervecería Boliviana Nacional (CBN)", "1020304050", "800-10-2030", "Av. Montes #400"),
                ("Distribuidora Cordillera", "2040608010", "2-2458900", "Zona El Alto, Parque Industrial"),
            ]:
                db.add(models.Proveedor(nombre=nombre, nit=nit, telefono=tel, direccion=dir_))

        if db.query(models.Cliente).count() == 0:
            for codigo, nombre, ci_nit, tel, dir_, tipo, limite in [
                ("CLI-001", "Tienda Don Pepe", "4567890", "71234567", "Calle Comercio #120", "Tienda", 2500.0),
                ("CLI-002", "Licorería El Barril", "7894561", "76543210", "Av. 6 de Agosto #850", "Licorería", 5000.0),
                ("CLI-003", "Bar Los Amigos", "3216549", "70112233", "Zona Sopocachi #45", "Bar", 3500.0),
            ]:
                db.add(
                    models.Cliente(
                        codigo=codigo,
                        nombre=nombre,
                        ci_nit=ci_nit,
                        telefono=tel,
                        direccion=dir_,
                        tipo_cliente=tipo,
                        limite_credito=limite,
                    )
                )

        db.commit()
    finally:
        if own_session:
            db.close()
