@echo off
chcp 65001 >nul
title SRS-001 - Sistema de Reserva de Salas
cd /d "%~dp0"

rem ============================================================
rem  SRS-001 - Sistema de Reserva de Salas
rem  Inicia la aplicacion verificando Python, dependencias,
rem  MySQL/XAMPP y la base de datos. La primera vez prepara
rem  todo automaticamente; despues solo abre la aplicacion.
rem  Si no encuentra MySQL, intenta instalar XAMPP solo.
rem ============================================================

rem ------------------------------------------------------------
rem  0) Buscar Python
rem ------------------------------------------------------------
set "PY_CMD="

where python >nul 2>nul
if not errorlevel 1 (
    python --version >nul 2>nul
    if not errorlevel 1 set "PY_CMD=python"
)

if not defined PY_CMD (
    where py >nul 2>nul
    if not errorlevel 1 set "PY_CMD=py -3"
)

if not defined PY_CMD (
    for /d %%p in ("%LOCALAPPDATA%\Programs\Python\Python*") do (
        if exist "%%p\python.exe" if not defined PY_CMD set "PY_CMD=%%p\python.exe"
    )
)

if not defined PY_CMD (
    for /d %%p in ("C:\Program Files\Python3*" "C:\Program Files (x86)\Python3*") do (
        if exist "%%p\python.exe" if not defined PY_CMD set "PY_CMD=%%p\python.exe"
    )
)

if not defined PY_CMD (
    echo.
    echo  [ERROR] No se encontro Python en este equipo.
    echo.
    echo  Solucion: instala Python 3 desde https://www.python.org/downloads/
    echo  IMPORTANTE: marca la casilla "Add python.exe to PATH" durante la instalacion.
    echo.
    pause
    exit /b 1
)
echo  [OK] Python encontrado:
call %PY_CMD% --version

rem ------------------------------------------------------------
rem  1) Dependencia: mysqlclient (MySQLdb)
rem ------------------------------------------------------------
call %PY_CMD% -c "import MySQLdb" >nul 2>nul
if errorlevel 1 (
    echo.
    echo  Instalando la dependencia mysqlclient, espera un momento...
    call %PY_CMD% -m pip --version >nul 2>nul
    if errorlevel 1 call %PY_CMD% -m ensurepip --upgrade >nul 2>nul
    call %PY_CMD% -m pip install mysqlclient
    call %PY_CMD% -c "import MySQLdb" >nul 2>nul
    if errorlevel 1 (
        echo.
        echo  [ERROR] No se pudo instalar la dependencia 'mysqlclient'.
        echo.
        echo  Solucion: revisa tu conexion a internet y vuelve a ejecutar este archivo.
        echo  Si continua fallando, instala Microsoft C++ Build Tools o consulta el README.
        echo.
        pause
        exit /b 1
    )
)
echo  [OK] Dependencias del proyecto verificadas.

rem ------------------------------------------------------------
rem  2) Buscar el cliente MySQL
rem ------------------------------------------------------------
set "MYSQL_EXE="
call :buscar_mysql

if not defined MYSQL_EXE call :instalar_xampp

if not defined MYSQL_EXE (
    echo.
    echo  [ERROR] No se encontro MySQL ni XAMPP en este equipo.
    echo.
    echo  Solucion: instala XAMPP desde https://www.apachefriends.org/
    echo  y ejecuta el archivo xampp-control.exe para iniciar MySQL.
    echo  Tambien puedes volver a ejecutar este archivo para intentar
    echo  la instalacion automatica.
    echo.
    pause
    exit /b 1
)
echo  [OK] Cliente MySQL encontrado: %MYSQL_EXE%

rem ------------------------------------------------------------
rem  3) Servidor MySQL en ejecucion
rem ------------------------------------------------------------
"%MYSQL_EXE%" -u root -e "SELECT 1" >nul 2>nul
if not errorlevel 1 goto :mysql_ok

echo.
echo  MySQL no esta encendido. Intentando iniciarlo automaticamente...
call :encender_mysql

"%MYSQL_EXE%" -u root -e "SELECT 1" >nul 2>nul
if errorlevel 1 goto :mysql_fallo
goto :mysql_ok

:mysql_fallo
echo.
echo  [ERROR] MySQL esta instalado pero el servidor no esta encendido.
echo.
echo  Solucion: si usas XAMPP, abre xampp-control.exe y presiona el
echo  boton "Start" de MySQL. Si usas MySQL propio, inicia el servicio
echo  MySQL desde el panel de servicios. Luego repite este archivo.
echo.
pause
exit /b 1

:mysql_ok
echo  [OK] Servidor MySQL respondiendo.

rem ------------------------------------------------------------
rem  4) Base de datos 'sistema_salas'
rem ------------------------------------------------------------
"%MYSQL_EXE%" -u root -e "USE sistema_salas" >nul 2>nul
if errorlevel 1 (
    echo.
    echo  Primera ejecucion: creando la base de datos e importando los datos...
    "%MYSQL_EXE%" -u root < "base_datos_reserva_salas.sql" >nul 2>nul
    if errorlevel 1 (
        echo.
        echo  [ERROR] No se pudo crear la base de datos.
        echo  Revisa que MySQL este encendido y vuelve a intentarlo.
        echo.
        pause
        exit /b 1
    )
    "%MYSQL_EXE%" -u root < "base_poblada.sql" >nul 2>nul
    echo  [OK] Base de datos creada con datos de prueba.
) else (
    echo  [OK] Base de datos 'sistema_salas' ya existe.
)

rem ------------------------------------------------------------
rem  5) Abrir la aplicacion
rem ------------------------------------------------------------
echo.
echo  Iniciando SRS-001...
echo.
call %PY_CMD% programa.py

if errorlevel 1 (
    echo.
    echo  [ERROR] La aplicacion se cerro con un error.
    echo  Revisa el mensaje anterior o consulta el README.
    echo.
    pause
)
exit /b 0


rem ============================================================
rem  SUBRUTINAS
rem ============================================================

:buscar_mysql
set "MYSQL_EXE="

rem 2a) mysql en el PATH
for /f "delims=" %%i in ('where mysql 2^>nul') do (
    if not defined MYSQL_EXE set "MYSQL_EXE=%%i"
)

rem 2b) XAMPP en cualquier unidad: C:\xampp, D:\xampp, etc.
if not defined MYSQL_EXE (
    for %%d in (C D E F G H I J K L M N O P Q R S T U V W X Y Z) do (
        if exist "%%d:\xampp\mysql\bin\mysql.exe" set "MYSQL_EXE=%%d:\xampp\mysql\bin\mysql.exe"
    )
)

rem 2c) XAMPP en otra carpeta del disco C
if not defined MYSQL_EXE (
    for /d %%d in ("C:\*xampp*") do (
        if exist "%%d\mysql\bin\mysql.exe" if not defined MYSQL_EXE set "MYSQL_EXE=%%d\mysql\bin\mysql.exe"
    )
)

rem 2d) MySQL instalado de forma independiente
if not defined MYSQL_EXE (
    for /d %%d in ("C:\Program Files\MySQL\MySQL Server *" "C:\Program Files (x86)\MySQL\MySQL Server *") do (
        if exist "%%d\bin\mysql.exe" if not defined MYSQL_EXE set "MYSQL_EXE=%%d\bin\mysql.exe"
    )
)

exit /b 0


:instalar_xampp
echo.
echo  No se encontro MySQL en este equipo.
echo.
echo  Se puede instalar XAMPP automaticamente con winget,
echo  el administrador de paquetes de Windows. La descarga es
echo  de unos 150 MB y puede pedir permiso de administrador.
echo.
choice /c SN /n /m "Deseas instalar XAMPP ahora? [S/N] "
if errorlevel 2 exit /b 0

where winget >nul 2>nul
if errorlevel 1 (
    echo.
    echo  winget no esta disponible en este equipo.
    echo  Solucion: instala XAMPP manualmente desde https://www.apachefriends.org/
    echo.
    pause
    exit /b 0
)

echo.
echo  Descargando e instalando XAMPP, esto puede tardar varios minutos...
winget install --id ApacheFriends.Xampp.8.2 -e --silent --accept-package-agreements --accept-source-agreements --disable-interactivity
if errorlevel 1 (
    echo.
    echo  No se pudo completar la instalacion automatica de XAMPP.
    echo  Solucion: instala XAMPP manualmente desde https://www.apachefriends.org/
    echo.
    pause
    exit /b 0
)

rem Volver a buscar mysql.exe tras la instalacion
call :buscar_mysql
if not defined MYSQL_EXE (
    echo.
    echo  XAMPP se instalo pero no se encontro mysql.exe.
    echo  Solucion: instala XAMPP manualmente o revisa la seccion anterior.
    echo.
    pause
    exit /b 0
)

rem Si el servidor no responde, intentar encenderlo
call :encender_mysql
exit /b 0


rem Intenta encender el servidor MySQL y espera hasta 60 segundos.
rem mysqld se ejecuta oculto, sin ventana que el usuario pueda cerrar.
:encender_mysql
set "XAMPP_DIR=%MYSQL_EXE:\mysql\bin\mysql.exe=%"
if /i "%XAMPP_DIR%"=="%MYSQL_EXE%" set "XAMPP_DIR="
if not defined XAMPP_DIR exit /b 0

set "VBS_MYSQL=%TEMP%\srs_mysql_oculto.vbs"
> "%VBS_MYSQL%" echo Set sh = CreateObject("Wscript.Shell")
if exist "%XAMPP_DIR%\mysql\bin\mysqld.exe" (
    >>"%VBS_MYSQL%" echo sh.Run """%XAMPP_DIR%\mysql\bin\mysqld.exe"" --defaults-file=""%XAMPP_DIR%\mysql\bin\my.ini"" --standalone", 0, False
) else if exist "%XAMPP_DIR%\mysql_start.bat" (
    >>"%VBS_MYSQL%" echo sh.Run "cmd /c ""%XAMPP_DIR%\mysql_start.bat""", 0, False
) else (
    del "%VBS_MYSQL%" >nul 2>nul
    exit /b 0
)
wscript //nologo "%VBS_MYSQL%"
del "%VBS_MYSQL%" >nul 2>nul

set "MYSQL_LISTO="
for /l %%i in (1,1,30) do (
    "%MYSQL_EXE%" -u root -e "SELECT 1" >nul 2>nul
    if not errorlevel 1 set "MYSQL_LISTO=1"
    if defined MYSQL_LISTO goto :encender_fin
    timeout /t 2 /nobreak >nul
)
:encender_fin
exit /b 0
