# SRS-001 - Sistema de Reserva de Salas

Aplicación de escritorio para reservar salas. Funciona en Windows y se conecta a una base de datos MySQL.

## Inicio de la aplicación

La forma recomendada de usar el programa es mediante el archivo `Iniciar_Sistema_Reserva_Salas.bat`, que verifica e instala automáticamente todo lo necesario. No requiere abrir una terminal ni escribir comandos.

### Antes de la primera vez

1. **Instala Python** (el lenguaje en el que está programada la aplicación).
   - Entra a https://www.python.org/downloads/ y descarga el instalador.
   - Al instalarlo, **marca la casilla que dice "Add python.exe to PATH"** (es importante para que el iniciador pueda encontrarlo).
   - Al terminar, deberías ver un mensaje de instalación completada.

2. **MySQL** (el servidor de base de datos). Tiene dos opciones:

   **Opción A — instalación automática (recomendada):**
   - No instales nada. Al ejecutar `Iniciar_Sistema_Reserva_Salas.bat`, si el programa no encuentra MySQL, te preguntará si deseas instalar **XAMPP** automáticamente y lo hará por ti (descarga de unos 150 MB; puede pedir permiso de administrador y requiere internet).
   - Si tu equipo no tiene `winget` o la instalación automática falla, el programa te indicará que instales XAMPP manualmente.

   **Opción B — instalación manual:**
   - Entra a https://www.apachefriends.org/ y descarga XAMPP para Windows.
   - Instálalo con las opciones por defecto.
   - Abre el programa llamado **xampp-control.exe** (está en la carpeta donde instalaste XAMPP, por ejemplo `C:\xampp`).
   - Presiona el botón **Start** que está al lado de **MySQL**. Debe aparecer el texto "Running" en verde.
   - Puedes dejar XAMPP abierto o minimizarlo; MySQL debe quedar encendido mientras uses la aplicación.
   - El iniciador busca MySQL automáticamente, así que funciona aunque XAMPP esté instalado en otra carpeta o en otro disco (D:\, E:\, etc.). También sirve si tienes MySQL instalado por su cuenta.

3. **Ejecuta el iniciador.**
   - Abre la carpeta del proyecto (donde está este README).
   - Haz **doble clic** en el archivo llamado **`Iniciar_Sistema_Reserva_Salas.bat`**.
   - La primera vez tardará unos minutos porque prepara todo automáticamente: instala la biblioteca `mysqlclient`, crea la base de datos e importa los datos de prueba. Verás mensajes como `[OK] ...` en la ventana negra.
   - Al final se abrirá la ventana de **Inicio de Sesión**.

### En las siguientes veces

Solo repite el paso 3: **doble clic en `Iniciar_Sistema_Reserva_Salas.bat`**. El archivo detecta que todo ya está listo y abre la aplicación directamente, sin reinstalar ni volver a importar datos.

> Nota: el iniciador intenta encender MySQL automáticamente cada vez que lo necesita; aun así, MySQL debe estar instalado y configurado en el equipo.

### Usuarios de prueba

| Usuario | Contraseña | Rol |
|---|---|---|
| Admin01 | 123 | Administrador |
| user01 | 555 | Empleado |

### Si aparece un error

La ventana negra indica en español qué componente falta y cómo resolverlo. Los casos más comunes:

- **"No se encontró Python"** → instala Python desde python.org y marca "Add python.exe to PATH" durante la instalación.
- **"No se encontró MySQL ni XAMPP"** → responde **S** cuando el iniciador ofrezca instalar XAMPP automáticamente, o instálalo manualmente desde apachefriends.org.
- **"MySQL está instalado pero el servidor no está encendido"** → el iniciador ya intentó encenderlo automáticamente; si falló, abre xampp-control.exe y presiona **Start** en MySQL, o inicia el servicio MySQL desde el panel de servicios.
- **"No se pudo instalar la dependencia mysqlclient"** → verifica tu conexión a internet e intenta nuevamente; si el problema persiste, consulta la sección de instalación manual más abajo.
- Si la ventana negra se cierra antes de poder leer el mensaje, vuelve a ejecutar el archivo; si el error continúa, anota el texto que aparece.

---

## Instalación manual (para desarrolladores)

Esta es la forma alternativa si prefieres preparar todo a mano o si el archivo `.bat` no funciona en tu equipo.

### Requisitos

- Python 3.10+
- MySQL (se recomienda XAMPP)
- Dependencia `mysqlclient` (`pip install mysqlclient`; en Windows puede requerir [mysqlclient-wheels](https://pypi.org/project/mysqlclient/) o compilar con Build Tools)

### Preparar la base de datos

1. Abre XAMPP e inicia **MySQL Server**.
2. En una terminal (CMD o PowerShell), dentro de la carpeta del proyecto:

   ```
   c:\xampp\mysql\bin\mysql -u root < base_datos_reserva_salas.sql
   c:\xampp\mysql\bin\mysql -u root < base_poblada.sql
   ```

### Ejecutar

```
python programa.py
```

---

## Funcionalidades

- **HU-01**: Inicio y cierre de sesión.
- **HU-02**: Listado de salas con filtro por capacidad mínima (**HU-14**). Las horas se muestran en formato 24 y 12 horas (ej: `08:00 (8:00 AM)`) y las fechas en formato `DD/MM/AAAA`.
- **HU-03**: Detalle de sala (doble clic sobre una sala) con sus reservas.
- **HU-04/HU-05**: Consulta de disponibilidad por fecha y horario, y creación de reserva.
- **HU-06**: Bloqueo de reservas duplicadas (constraint UNIQUE + mensaje claro).
- **HU-07**: "Mis reservas" para empleados.
- **HU-08**: Cancelación de reservas (solo futuras o del día actual).
- **HU-09**: Registro y edición de salas, y creación de usuarios (solo admin).
- **HU-10**: Vista de todas las reservas (solo admin).
- **HU-13**: Mensaje claro ante credenciales incorrectas.

## Estructura

- `Iniciar_Sistema_Reserva_Salas.bat` — iniciador de doble clic que verifica todo y abre la aplicación.
- `conexion.py` — conexión singleton a MySQL y clase abstracta `ActiveRecord`.
- `consulta_salas.py` — modelos `Usuario`, `Administrador`, `Empleado`, `Sala`, `Horario`, `Reserva`.
- `admin_opc.py` — operaciones administrativas de salas por consola.
- `programa.py` — interfaz gráfica Tkinter.
- `main.py` — listado de salas por consola.
- `base_datos_reserva_salas.sql` — esquema de la base de datos.
- `base_poblada.sql` — datos de prueba.
