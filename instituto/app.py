import sqlite3

conn = sqlite3.connect('instituto.db')

conn.execute(
    """
    CREATE TABLE IF NOT EXISTS cursos(
        id INTEGER PRIMARY KEY,
        descripcion TEXT NOT NULL,
        horas INTEGER NOT NULL
    )
    
    """
)
conn.execute(
    """
    CREATE TABLE IF NOT EXISTS estudiantes(
        id INTEGER PRIMARY KEY,
        nombre TEXT NOT NULL,
        apellido TEXT NOT NULL,
        fecha_nacimiento DATE NOT NULL
    )
    """
)

conn.execute(
    """
    CREATE TABLE IF NOT EXISTS inscripciones(
        id INTEGER PRIMARY KEY,
        fecha TEXT NOT NULL,
        curso_id INTEGER NOT NULL,
        estudiante_id INTEGER NOT NULL,
        FOREIGN KEY (curso_id) REFERENCES cursos(id)
        FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id)
    )
    """
)


# conn.execute(
#     """
#     INSERT INTO cursos (descripcion, horas) 
#     VALUES ('python de cero', 20)
#     """
# )

# conn.execute(
#     """
#     INSERT INTO estudiantes (nombre, apellido, fecha_nacimiento) 
#     VALUES ('Juan', 'Perez', '2000-01-01')
#     """
# )


conn.execute(
    """
    INSERT INTO inscripciones (fecha, curso_id, estudiante_id) 
    VALUES ('2023-01-01', 1, 1)
    """
)
conn.execute(
    """
    INSERT INTO inscripciones (fecha, curso_id, estudiante_id) 
    VALUES ('2023-01-01', 1, 1)
    """
)
conn.commit()

cursor = conn.execute("SELECT * FROM cursos")
for row in cursor:
    print(row)

print("\n ESTUDIANTES")
cursor = conn.execute("SELECT * FROM estudiantes")
for fila in cursor:  
    print(fila)

print("\n INSCRIPCIONES")
cursor = conn.execute("SELECT * FROM inscripciones")
for fila in cursor:  
    print(fila)
