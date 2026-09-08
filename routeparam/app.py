from flask import Flask

app = Flask(__name__)

@app.route("/usuario/<nombre>")
def perfil_usuario(nombre):
    return f"Perfil de:<strong>{nombre}</strong>"


@app.route("/post/<id>")
def ver_post(id):
    return f"mostrando el post: <strong>{id}</strong>"


@app.route("/categoria/<categoria>/<producto>")
def productos(categoria,producto):
    return f"Productos en la categoría: <strong>{categoria}</strong> - <strong>{producto}</strong>"


#tarea echo


@app.route("/email/<email>")
def correo_electronico(email):
    return f"correo electronico :<strong>{email}</strong>"

@app.route("/departamentos/<departamento>/<provincia>")
def perfil_departamento(departamento, provincia):
    return f"Perfil de departamento: <strong>{departamento}</strong> , <strong>{provincia}</strong>"
if __name__ == "__main__":
    app.run(debug=True)

