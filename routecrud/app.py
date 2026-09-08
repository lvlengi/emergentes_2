from flask import Flask, request, jsonify
app = Flask(__name__)

tareas =[    {'id':1,'tarea':'aprendre flask','completada':False},
             {'id':2,'tarea':'practicar flask','completada':False}
]

#get - obtener todas las tareas 
@app.route('/api/tareas', methods=['GET'])
def listar_tareas():
    return jsonify(tareas)

#GET - obtener una tarea especifica

@app.route('/api/tareas/<int:tarea_id>', methods=['GET'])
def obtener_tarea(tarea_id):
    tarea = None
    for t in tareas:
        if t['id'] == tarea_id:
            tarea = t
            break
    if tarea:
        return jsonify(tarea)
    return jsonify({'error': 'Tarea no encontrada'}), 404

#post - crear una tarea 
@app.route('/api/tareas', methods=['POST'])
def crear_tarea():
    nueva_tarea= {
        'id': len(tareas)+1,
        'tarea': request.json.get('tarea', ''),
        'completada': request.json.get('completada', False)
    }
    tareas.append(nueva_tarea)
    return jsonify(nueva_tarea), 201

# Operación PUT para actualizar una tarea
@app.route('/api/tareas/<int:tarea_id>', methods=['PUT'])
def actualizar_tarea(tarea_id):
    tarea = None
    for t in tareas:
        if t['id'] == tarea_id:
            tarea = t
            break
    if tarea:
        tarea['tarea'] = request.json.get('tarea', tarea['tarea'])
        tarea['completada'] = request.json.get('completada', tarea['completada'])
        return jsonify(tarea), 200
    return jsonify({'error': 'Tarea no encontrada'}), 404

#DELETE - ELIMINAR UNA TAREA
@app.route('/api/tareas/<int:tarea_id>', methods=['DELETE'])
def eliminar_tarea(tarea_id):
    global tareas
    tareas = [t for t in tareas if t['id'] != tarea_id]
    return jsonify({'MENSAJE': 'Tarea eliminada correctamente'}),200

#Funcionalidades nuevas

# Funcionalidad nueva 1: Ruta de búsqueda por texto en el nombre de la tarea
@app.route('/api/tareas/buscar', methods=['GET'])
def buscar_tareas():
    texto = request.args.get('texto', '').lower()
    resultados = [t for t in tareas if texto in t['tarea'].lower()]
    return jsonify(resultados), 200

# Funcionalidad nueva 2: Ruta para obtener únicamente las tareas completadas
@app.route('/api/tareas/completadas', methods=['GET'])
def obtener_completadas():
    completadas = [t for t in tareas if t['completada'] == True]
    return jsonify(completadas), 200

if __name__ == '__main__':
    app.run(debug=True)

