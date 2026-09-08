from flask import Flask

app=Flask(__name__)


@app.route("/cadena/<string:nombre>")
def demo_cadena(nombre):
    return f"cadena: {nombre} => Tipo de dato: {type(nombre).__name__}"

@app.route("/entero/<int:numero>")
def demo_entero(numero):
    return f"entero: {numero} => Tipo de dato: {type(numero).__name__}"

@app.route("/decimal/<float:numero>")
def demo_float(numero):
    return f"Float: {numero} => Tipo de dato: {type(numero).__name__}"


#
#especificar una ruta con path 
@app.route("/ruta/<path:ruta>")
def demo_ruta(ruta):
    return f"ruta: {ruta}"

#Agregar dos rutas nuevas con tipos de datos distintos a los usados en el video (por
#ejemplo, combinaciones propias o usando path).
@app.route("/usuario/<string:nombre>/<int:numero>")
def usuario(nombre,numero):
    return f"usuario: {nombre} => Tipo de dato: {type(nombre).__name__} \nedad: {numero} => Tipo de dato: {type(numero).__name__}"

@app.route("/producto/<string:nombre>/<int:cantidad>/<float:precio>")
def productos(nombre, cantidad, precio):
    return (
        f"nombre del producto: {nombre} => Tipo de dato: {type(nombre).__name__} <br>"
        f"cantidad: {cantidad} => Tipo de dato: {type(cantidad).__name__} <br>"
        f"precio: {precio} => Tipo de dato: {type(precio).__name__}"
    )

if __name__ == "__main__":
    app.run(debug=True) 