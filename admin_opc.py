from consulta_salas import Sala, Administrador

# Registrar y editar salas (Admin)
def registrar_sala(usuario_actual, nombre, ubicacion, capacidad, estado):
    if not isinstance(usuario_actual, Administrador):
        print("No autorizado: solo un administrador puede registrar salas.")
        return None

    nueva_sala = Sala(None, nombre, ubicacion, capacidad, estado)
    nueva_sala.guardar()

    return nueva_sala

def editar_sala(usuario_actual, id_sala, nombre, ubicacion, capacidad, estado):
    if not isinstance(usuario_actual, Administrador):
        print("No autorizado: solo un administrador puede editar salas.")
        return None

    # Creas el objeto con los nuevos datos
    sala = Sala(id_sala, nombre, ubicacion, capacidad, estado)

    try:
        # El método se encarga de verificar si el ID existe y actualizar
        sala.actualizar()
        return sala
    except ValueError as e:
        print(e)
        return None

def eliminar_sala(usuario_actual, id_sala):
    if not isinstance(usuario_actual, Administrador):
        print("No autorizado: solo un administrador puede eliminar salas.")
        return None

    sala = Sala.buscar_por_id(id_sala)

    if sala is None:
        print(f"No existe una sala con ID {id_sala}.")
        return None

    try:
        sala.eliminar()
        return sala
    except ValueError as e:
        print(e)
        return None

def listar_salas(usuario_actual, capacidad_minima=None):
    if not isinstance(usuario_actual, Administrador):
        print("No autorizado: solo un administrador puede listar salas con este filtro.")
        return []

    return Sala.buscar_todos(capacidad_minima=capacidad_minima)
