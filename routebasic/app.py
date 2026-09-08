from flask import Flask 

app = Flask (__name__)
#PAGINA DE INICIO
@app.route("/")
def inicio():
    return "<h1>Pagina de INICIO"
#RUTA DE ACERCA DE
@app.route("/acerca-de")
def acerca_de():
    return "<h1>Pagina de ACERCA DE</h1>"
#RUTA DE CONTACTO
@app.route("/contacto")
def contacto():
    return "<h1>Pagina de CONTACTO</h1>"
#RUTA DE INFORMACION
@app.route("/info")
@app.route("/informacion")
@app.route("/about")
def informacion():
    return "<h1>Pagina de INFORMACION</h1>"

#Ruteo básico agregamos productos y servicios
#RUTA DE PRODUCTOS
@app.route("/productos")
def productos():
    return "<h1>Pagina de PRODUCTOS</h1>"
#ruta de servicios 
@app.route("/servicios")
def servicios():
    return "<h1>Pagina de SERVICIOS</h1>"


if __name__ == "__main__":
    app.run(debug = True)
