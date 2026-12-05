import tkinter as tk
from tkinter import messagebox
import tkinter.ttk as ttk
import MySQLdb
from consulta_salas import *
from datetime import datetime, date, time, timedelta


VENTANA_DIMENSIONES = '800x600'
usuario_tipo_actual = None
usuario_actual = None


def _configurar_ventana(ventana, ancho, alto):
    """Define un tamaño inicial adecuado y un mínimo para que todos los
    controles (incluidos los botones inferiores) siempre sean visibles."""
    ventana.minsize(ancho, alto)
    ventana.geometry(f"{ancho}x{alto}")


def _partes_hora(hora):
    """Normaliza una hora (timedelta, time, datetime o str 'HH:MM[:SS]')
    a una tupla (hora_24, minuto)."""
    if isinstance(hora, timedelta):
        total_segundos = int(hora.total_seconds())
        return (total_segundos // 3600) % 24, (total_segundos // 60) % 60
    if isinstance(hora, time):
        return hora.hour, hora.minute
    if isinstance(hora, datetime):
        return hora.hour, hora.minute
    texto = str(hora).strip()
    partes = texto.split(":")
    try:
        h = int(partes[0]) % 24
        m = int(partes[1]) if len(partes) > 1 else 0
    except (ValueError, IndexError):
        return 0, 0
    return h, m


def _formatear_hora(hora):
    """Devuelve la hora en formato 'HH:MM (H:MM AM/PM)', mostrando ambos
    formatos 24h y 12h. Solo afecta la presentación, no los datos."""
    h, m = _partes_hora(hora)
    sufijo = "AM" if h < 12 else "PM"
    h12 = h % 12 or 12
    return f"{h:02d}:{m:02d} ({h12}:{m:02d} {sufijo})"


def _a_fecha(valor):
    """Normaliza una fecha (date, datetime o texto) a un objeto date.
    Acepta AAAA-MM-DD, DD/MM/AAAA y DD-MM-AAAA. Devuelve None si no es válida."""
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = str(valor).strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    return None


def _formatear_fecha(valor):
    """Muestra la fecha como DD/MM/AAAA sin alterar el dato guardado."""
    fecha = _a_fecha(valor)
    return fecha.strftime("%d/%m/%Y") if fecha else str(valor)


def mostrar_ventana(tipo: str = 'info', mensaje: str = None, padre=None):
    if mensaje is None:
        mensaje = 'Mensaje predeterminado'
    match tipo:
        case 'info':
            messagebox.showinfo('Información', mensaje, parent=padre)
        case 'error':
            messagebox.showerror('Error', mensaje, parent=padre)
        case 'advertencia':
            messagebox.showwarning('Advertencia', mensaje, parent=padre)


def _formatear_reserva(reserva):
    return (
        reserva.obtener_id(),
        reserva.obtener_usuario().obtener_nombre(),
        reserva.obtener_sala().obtener_nombre(),
        _formatear_fecha(reserva.obtener_fecha()),
        (
            f"{_formatear_hora(reserva.obtener_horario().obtener_hora_inicio())} - "
            f"{_formatear_hora(reserva.obtener_horario().obtener_hora_fin())}"
        )
    )


def _crear_tabla_reservas(padre):
    columnas = ("id", "usuario", "sala", "fecha", "horario")

    tabla = ttk.Treeview(padre, columns=columnas, show="headings")

    tabla.heading("id", text="ID")
    tabla.heading("usuario", text="Usuario")
    tabla.heading("sala", text="Sala")
    tabla.heading("fecha", text="Fecha")
    tabla.heading("horario", text="Horario")

    tabla.column("id", width=60)
    tabla.column("usuario", width=150)
    tabla.column("sala", width=180)
    tabla.column("fecha", width=120)
    tabla.column("horario", width=270)

    tabla.pack(fill="both", expand=True, padx=10, pady=10)

    return tabla


def _puede_cancelar(reserva):
    """Solo se pueden cancelar reservas futuras o del día actual."""
    try:
        fecha_reserva = _a_fecha(reserva.obtener_fecha())
        if fecha_reserva is None:
            return False
        return fecha_reserva >= date.today()
    except (ValueError, TypeError):
        return False


def ver_reservas(usuario=None):
    """
    Muestra las reservas. Si se pasa un usuario, muestra solo las suyas (HU-07).
    Si es None, muestra todas (HU-10, solo admin).
    """
    es_admin = usuario is None
    titulo = "Todas las Reservas" if es_admin else "Mis Reservas"

    ventana = tk.Toplevel()
    ventana.title(titulo)
    _configurar_ventana(ventana, 950, 580)

    tk.Label(
        ventana,
        text=titulo,
        font=("Arial", 14, "bold")
    ).pack(pady=10)

    tabla = _crear_tabla_reservas(ventana)

    reservas = (
        Reserva.buscar_todos() if es_admin
        else Reserva.buscar_por_usuario(usuario)
    )

    if len(reservas) == 0:
        mostrar_ventana(
            "info",
            "No existen reservas registradas.",
            ventana
        )
    else:
        for reserva in reservas:
            tabla.insert("", "end", iid=str(reserva.obtener_id()),
                         values=_formatear_reserva(reserva))

    ids_reservas = {r.obtener_id(): r for r in reservas}

    def cancelar_reserva():
        seleccion = tabla.selection()
        if not seleccion:
            mostrar_ventana("advertencia", "Seleccione una reserva para cancelar.", ventana)
            return

        reserva = ids_reservas.get(int(seleccion[0]))
        if reserva is None:
            return

        if not _puede_cancelar(reserva):
            mostrar_ventana(
                "advertencia",
                "Solo se pueden cancelar reservas de hoy o futuras.",
                ventana
            )
            return

        if not messagebox.askyesno(
            "Confirmar",
            f"¿Cancelar la reserva N°{reserva.obtener_id()} de "
            f"{reserva.obtener_sala().obtener_nombre()}?",
            parent=ventana
        ):
            return

        try:
            reserva.eliminar()
            tabla.delete(seleccion[0])
            mostrar_ventana("info", "Reserva cancelada correctamente.", ventana)
        except Exception as e:
            mostrar_ventana("error", f"Error al cancelar la reserva:\n{e}", ventana)

    if reservas:
        tk.Button(
            ventana,
            text="Cancelar Reserva",
            width=20,
            font=("Arial", 10),
            command=cancelar_reserva
        ).pack(pady=10)


def detalle_sala(sala):
    """HU-03: muestra el detalle de una sala y sus reservas."""
    ventana = tk.Toplevel()
    ventana.title(f"Detalle de sala: {sala.obtener_nombre()}")
    _configurar_ventana(ventana, 950, 580)

    info = (
        f"ID: {sala.obtener_id()}\n"
        f"Nombre: {sala.obtener_nombre()}\n"
        f"Ubicación: {sala.obtener_ubicacion()}\n"
        f"Capacidad: {sala.obtener_capacidad()} personas\n"
        f"Estado: {sala.obtener_estado()}"
    )

    tk.Label(ventana, text=info, font=("Arial", 11), justify="left").pack(pady=10)

    tk.Label(
        ventana,
        text="Reservas de esta sala",
        font=("Arial", 12, "bold")
    ).pack(pady=(10, 0))

    tabla = _crear_tabla_reservas(ventana)

    reservas = Reserva.buscar_por_sala(sala)

    if len(reservas) == 0:
        tk.Label(ventana, text="No hay reservas para esta sala.").pack(pady=10)
    else:
        for reserva in reservas:
            tabla.insert("", "end", values=_formatear_reserva(reserva))


def reservar_sala():

    ventana = tk.Toplevel()
    ventana.title("Reserva de Sala")
    _configurar_ventana(ventana, 560, 460)

    tk.Label(
        ventana,
        text="Registro de Reserva",
        font=("Arial", 12, "bold")
    ).pack(pady=10)

    # Fecha
    tk.Label(
        ventana,
        text="Fecha (DD/MM/AAAA):"
    ).pack()

    fecha_entry = tk.Entry(
        ventana,
        width=20
    )

    fecha_entry.pack(pady=5)

    # Horario
    tk.Label(
        ventana,
        text="Horario:"
    ).pack()

    horarios = Horario.buscar_todos()

    horario_combo = ttk.Combobox(
        ventana,
        state="readonly",
        width=40
    )

    horario_combo["values"] = [
        f"{_formatear_hora(h.obtener_hora_inicio())} - "
        f"{_formatear_hora(h.obtener_hora_fin())}"
        for h in horarios
    ]

    horario_combo.pack(pady=5)

    # Salas
    tk.Label(
        ventana,
        text="Sala disponible:"
    ).pack()

    sala_combo = ttk.Combobox(
        ventana,
        state="readonly",
        width=40
    )

    sala_combo.pack(pady=5)

    salas_disponibles = []

    def actualizar_salas(event=None):

        nonlocal salas_disponibles

        fecha = fecha_entry.get().strip()

        if horario_combo.current() == -1:
            return

        fecha_norm = _a_fecha(fecha)
        if fecha_norm is None:
            return

        horario = horarios[horario_combo.current()]

        salas_disponibles = Sala.buscar_disponibles(
            fecha_norm.strftime("%Y-%m-%d"),
            horario.obtener_id()
        )

        sala_combo["values"] = [
            f"{s.obtener_nombre()} (ID:{s.obtener_id()})"
            for s in salas_disponibles
        ]

        if len(salas_disponibles) > 0:
            sala_combo.current(0)
        else:
            sala_combo.set("")

    horario_combo.bind(
        "<<ComboboxSelected>>",
        actualizar_salas
    )

    fecha_entry.bind(
        "<KeyRelease>",
        actualizar_salas
    )

    def guardar_reserva():

        fecha = fecha_entry.get().strip()

        fecha_reserva = _a_fecha(fecha)

        if fecha_reserva is None:
            mostrar_ventana(
                "error",
                "La fecha debe tener formato DD/MM/AAAA.",
                ventana
            )
            return

        if fecha_reserva < date.today():

            mostrar_ventana(
                "error",
                "No es posible reservar una fecha anterior al día de hoy.",
                ventana
            )

            return
        if horario_combo.current() == -1:
            mostrar_ventana(
                "error",
                "Debe seleccionar un horario.",
                ventana
            )
            return

        if sala_combo.current() == -1:
            mostrar_ventana(
                "error",
                "Debe seleccionar una sala.",
                ventana
            )
            return

        try:

            horario = horarios[horario_combo.current()]
            sala = salas_disponibles[sala_combo.current()]

            reserva = Reserva(
                usuario_actual,
                sala,
                horario,
                fecha_reserva.strftime("%Y-%m-%d")
            )

            reserva.guardar()

            mostrar_ventana(
                "info",
                "Reserva registrada correctamente.",
                ventana
            )

            ventana.destroy()

        except ValueError as e:

            mostrar_ventana(
                "advertencia",
                str(e),
                ventana
            )

        except Exception as e:

            mostrar_ventana(
                "error",
                f"Error al guardar la reserva:\n{e}",
                ventana
            )

    tk.Button(
        ventana,
        text="Guardar Reserva",
        width=20,
        font=("Arial", 10, "bold"),
        command=guardar_reserva
    ).pack(pady=15)


def formulario_sala(sala=None, ventana_principal=None):
    """HU-09: formulario para crear o editar una sala (solo admin)."""
    editando = sala is not None

    ventana = tk.Toplevel()
    ventana.title("Editar Sala" if editando else "Crear Sala")
    _configurar_ventana(ventana, 480, 420)

    tk.Label(
        ventana,
        text="Editar Sala" if editando else "Registrar Sala",
        font=("Arial", 12, "bold")
    ).pack(pady=10)

    tk.Label(ventana, text="Nombre:").pack()
    nombre_entry = tk.Entry(ventana, width=35)
    nombre_entry.pack(pady=3)

    tk.Label(ventana, text="Ubicación:").pack()
    ubicacion_entry = tk.Entry(ventana, width=35)
    ubicacion_entry.pack(pady=3)

    tk.Label(ventana, text="Capacidad:").pack()
    capacidad_entry = tk.Entry(ventana, width=10)
    capacidad_entry.pack(pady=3)

    tk.Label(ventana, text="Estado:").pack()
    estado_combo = ttk.Combobox(
        ventana,
        state="readonly",
        width=33,
        values=["Disponible", "En mantenimiento"]
    )
    estado_combo.pack(pady=3)

    if editando:
        nombre_entry.insert(0, sala.obtener_nombre())
        ubicacion_entry.insert(0, sala.obtener_ubicacion())
        capacidad_entry.insert(0, str(sala.obtener_capacidad()))
        estado_combo.set(sala.obtener_estado())
    else:
        estado_combo.current(0)

    def guardar():
        nombre = nombre_entry.get().strip()
        ubicacion = ubicacion_entry.get().strip()
        capacidad_txt = capacidad_entry.get().strip()

        if not nombre or not ubicacion:
            mostrar_ventana("error", "Nombre y ubicación son obligatorios.", ventana)
            return

        try:
            capacidad = int(capacidad_txt)
            if capacidad <= 0:
                raise ValueError
        except ValueError:
            mostrar_ventana("error", "La capacidad debe ser un número entero mayor a 0.", ventana)
            return

        estado = estado_combo.get()
        if not estado:
            mostrar_ventana("error", "Debe seleccionar un estado.", ventana)
            return

        try:
            if editando:
                sala_actualizada = Sala(
                    sala.obtener_id(), nombre, ubicacion, capacidad, estado
                )
                sala_actualizada.actualizar()
                mostrar_ventana("info", "Sala actualizada correctamente.", ventana)
            else:
                nueva_sala = Sala(None, nombre, ubicacion, capacidad, estado)
                nueva_sala.guardar()
                mostrar_ventana("info", "Sala registrada correctamente.", ventana)

            ventana.destroy()

            if ventana_principal is not None:
                _cargar_salas_en_ventana(ventana_principal)

        except Exception as e:
            mostrar_ventana("error", f"Error al guardar la sala:\n{e}", ventana)

    tk.Button(
        ventana,
        text="Guardar",
        width=20,
        font=("Arial", 10, "bold"),
        command=guardar
    ).pack(pady=15)


def formulario_usuario():
    """Formulario para que un administrador cree un nuevo usuario."""
    ventana = tk.Toplevel()
    ventana.title("Crear Usuario")
    _configurar_ventana(ventana, 480, 520)

    tk.Label(
        ventana,
        text="Crear Usuario",
        font=("Arial", 12, "bold")
    ).pack(pady=10)

    campos = {}
    etiquetas = [
        ("username", "Usuario:"),
        ("nombre", "Nombre:"),
        ("apellido", "Apellido:"),
        ("telefono", "Teléfono:"),
        ("email", "Email:"),
        ("password", "Contraseña:"),
    ]

    for clave, etiqueta in etiquetas:
        tk.Label(ventana, text=etiqueta).pack()
        entry = tk.Entry(ventana, width=35)
        if clave == "password":
            entry.config(show="*")
        entry.pack(pady=3)
        campos[clave] = entry

    tk.Label(ventana, text="Tipo de usuario:").pack()
    tipo_combo = ttk.Combobox(
        ventana,
        state="readonly",
        width=33,
        values=["empleado", "administrador"]
    )
    tipo_combo.current(0)
    tipo_combo.pack(pady=3)

    def guardar():
        datos = {k: e.get().strip() for k, e in campos.items()}

        if not all([datos["username"], datos["nombre"], datos["apellido"],
                    datos["password"]]):
            mostrar_ventana("error", "Usuario, nombre, apellido y contraseña son obligatorios.", ventana)
            return

        try:
            Usuario.crear_usuario(
                username=datos["username"],
                nombre=datos["nombre"],
                apellido=datos["apellido"],
                telefono=datos["telefono"],
                email=datos["email"],
                password=datos["password"],
                tipo_usuario=tipo_combo.get()
            )
            mostrar_ventana("info", "Usuario creado correctamente.", ventana)
            ventana.destroy()
        except MySQLdb.IntegrityError:
            mostrar_ventana("error", "El nombre de usuario o el email ya existen.", ventana)
        except Exception as e:
            mostrar_ventana("error", f"Error al crear el usuario:\n{e}", ventana)

    tk.Button(
        ventana,
        text="Crear Usuario",
        width=20,
        font=("Arial", 10, "bold"),
        command=guardar
    ).pack(pady=15)


def _cargar_salas_en_ventana(ventana, capacidad_minima=None):
    """Carga (o recarga) la tabla de salas en la ventana principal."""
    if capacidad_minima is None:
        capacidad_minima = getattr(ventana, '_capacidad_minima', None)
    else:
        ventana._capacidad_minima = capacidad_minima

    tabla = ventana._tabla_salas
    tabla.delete(*tabla.get_children())

    salas = Sala.buscar_todos(capacidad_minima=capacidad_minima)

    if len(salas) == 0:
        mostrar_ventana(
            'info',
            'No hay salas que coincidan con el filtro.' if capacidad_minima
            else 'No hay salas registradas',
            ventana
        )
        return

    for sala in salas:
        tabla.insert(
            '', 'end', iid=str(sala.obtener_id()),
            values=(
                sala.obtener_id(),
                sala.obtener_nombre(),
                sala.obtener_ubicacion(),
                sala.obtener_capacidad(),
                sala.obtener_estado()
            )
        )


def ventana_salas():
    global usuario_actual, usuario_tipo_actual

    ventana = tk.Tk()
    ventana.title('Listado de salas')
    _configurar_ventana(ventana, *map(int, VENTANA_DIMENSIONES.split('x')))

    tk.Label(
        ventana,
        text=f"Bienvenido {usuario_actual.obtener_nombre()}",
        font=("Arial", 12, "bold")
    ).pack(pady=10)

    tk.Button(
        ventana,
        text="Reservar Sala",
        width=30,
        font=('Arial', 10),
        command=lambda: reservar_sala()
    ).pack(pady=8)

    # HU-07 / HU-10: cada usuario ve sus reservas; el admin ve todas
    if usuario_tipo_actual == "administrador":
        tk.Button(
            ventana,
            text="Ver todas las reservas",
            width=30,
            font=('Arial', 10),
            command=lambda: ver_reservas()
        ).pack(pady=8)
    else:
        tk.Button(
            ventana,
            text="Mis reservas",
            width=30,
            font=('Arial', 10),
            command=lambda: ver_reservas(usuario_actual)
        ).pack(pady=8)

    # HU-14: filtro por capacidad mínima
    filtro_frame = tk.Frame(ventana)
    filtro_frame.pack(pady=4)

    tk.Label(filtro_frame, text="Capacidad mínima:").pack(side='left')

    capacidad_entry = tk.Entry(filtro_frame, width=8)
    capacidad_entry.pack(side='left', padx=5)

    def aplicar_filtro():
        texto = capacidad_entry.get().strip()
        capacidad_min = None
        if texto:
            try:
                capacidad_min = int(texto)
                if capacidad_min < 0:
                    raise ValueError
            except ValueError:
                mostrar_ventana("error", "La capacidad mínima debe ser un número entero.", ventana)
                return
        ventana._capacidad_minima = capacidad_min
        _cargar_salas_en_ventana(ventana, capacidad_min)

    tk.Button(
        filtro_frame,
        text="Filtrar",
        width=10,
        command=aplicar_filtro
    ).pack(side='left', padx=5)

    def limpiar_filtro():
        capacidad_entry.delete(0, 'end')
        ventana._capacidad_minima = None
        _cargar_salas_en_ventana(ventana, None)

    tk.Button(
        filtro_frame,
        text="Limpiar",
        width=10,
        command=limpiar_filtro
    ).pack(side='left', padx=5)

    titulo = tk.Label(ventana, text='Listado de salas', font=('Arial', 16, 'bold'))
    titulo.pack(pady=10)

    columnas = ('id', 'nombre', 'ubicacion', 'capacidad', 'estado')
    tabla = ttk.Treeview(ventana, columns=columnas, show='headings')

    tabla.heading('id', text='ID')
    tabla.heading('nombre', text='Nombre')
    tabla.heading('ubicacion', text='Ubicación')
    tabla.heading('capacidad', text='Capacidad')
    tabla.heading('estado', text='Estado')

    tabla.column('id', width=40)
    tabla.column('nombre', width=140)
    tabla.column('ubicacion', width=120)
    tabla.column('capacidad', width=80)
    tabla.column('estado', width=120)

    tabla.pack(fill='both', expand=True, padx=15, pady=10)
    ventana._tabla_salas = tabla

    _cargar_salas_en_ventana(ventana)

    # HU-03: doble clic muestra el detalle de la sala
    def on_doble_clic(event):
        seleccion = tabla.selection()
        if not seleccion:
            return
        sala = Sala.buscar_por_id(int(seleccion[0]))
        if sala:
            detalle_sala(sala)

    tabla.bind('<Double-1>', on_doble_clic)

    if usuario_tipo_actual == "administrador":
        frame_botones = tk.Frame(ventana)
        frame_botones.pack(pady=8)

        def sala_seleccionada():
            seleccion = tabla.selection()
            if not seleccion:
                mostrar_ventana("advertencia", "Seleccione una sala de la tabla.", ventana)
                return None
            return Sala.buscar_por_id(int(seleccion[0]))

        def editar_sala_seleccionada():
            sala = sala_seleccionada()
            if sala:
                formulario_sala(sala, ventana)

        tk.Button(
            frame_botones,
            text="Crear Sala",
            width=20,
            font=('Arial', 10),
            command=lambda: formulario_sala(ventana_principal=ventana)
        ).pack(side='left', padx=5)

        tk.Button(
            frame_botones,
            text="Editar Sala",
            width=20,
            font=('Arial', 10),
            command=editar_sala_seleccionada
        ).pack(side='left', padx=5)

        tk.Button(
            frame_botones,
            text="Crear Usuario",
            width=20,
            font=('Arial', 10),
            command=lambda: formulario_usuario()
        ).pack(side='left', padx=5)

    # HU-01: cierre de sesión
    tk.Button(
        ventana,
        text="Cerrar Sesión",
        width=20,
        font=('Arial', 10),
        command=lambda: cerrar_sesion(ventana)
    ).pack(pady=8)

    ventana.mainloop()


def cerrar_sesion(ventana):
    global usuario_actual, usuario_tipo_actual
    usuario_actual = None
    usuario_tipo_actual = None
    ventana.destroy()
    ventana_login()


def ventana_login():
    login = tk.Tk()
    login.title("Inicio de Sesión")
    _configurar_ventana(login, 430, 280)

    tk.Label(login, text="Usuario").pack(pady=5)
    username_entry = tk.Entry(login, width=30)
    username_entry.pack()

    tk.Label(login, text="Contraseña").pack(pady=5)
    password_entry = tk.Entry(login, width=30, show="*")
    password_entry.pack()

    def iniciar_sesion():
        global usuario_actual, usuario_tipo_actual
        username = username_entry.get().strip()
        password = password_entry.get()

        if not username or not password:
            mostrar_ventana("error", "Debe ingresar usuario y contraseña.", login)
            if username:
                password_entry.focus_set()
            else:
                username_entry.focus_set()
            return

        try:
            usuario = Usuario.iniciar_sesion(username, password)
            if usuario is None:
                # HU-13: mensaje claro ante credenciales incorrectas
                mostrar_ventana("error", "Usuario o contraseña incorrectos.", login)
                # Se conserva el usuario, se borra la contraseña y el foco
                # vuelve al campo Contraseña.
                password_entry.delete(0, 'end')
                password_entry.focus_set()
                return

            usuario_actual = usuario
            if isinstance(usuario, Administrador):
                usuario_tipo_actual = "administrador"
            else:
                usuario_tipo_actual = "empleado"

            login.destroy()
            ventana_salas()
        except Exception as e:
            mostrar_ventana("error", f"Error al iniciar sesión:\n{e}", login)

    tk.Button(login, text="Iniciar Sesión", command=iniciar_sesion).pack(pady=15)

    # Navegación con Enter y foco inicial en Usuario
    username_entry.bind("<Return>", lambda event: password_entry.focus_set())
    password_entry.bind("<Return>", lambda event: iniciar_sesion())
    username_entry.focus_set()

    login.mainloop()


if __name__ == '__main__':
    ventana_login()
