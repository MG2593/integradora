"""
Reportes a partir de archivos JSONL (versión Flask).

Propósito:
Leer Network_Logs.jsonl e Inventario_Red.jsonl y devolver resúmenes
para mostrarlos en la página HTML de dispositivos.
"""

import json
from collections import Counter
import warnings

from Output import ARCHIVO_INVENTARIO, ARCHIVO_LOG


def leer_jsonl(nombre_archivo):
    """
    Lee un archivo JSONL completo y devuelve una lista de dicts.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    nombre_archivo (str): Ruta del archivo .jsonl.

    Salida:
    list: Registros válidos leídos (lista vacía si el archivo no existe).
    """
    registros = []
    try:
        with open(nombre_archivo, "r", encoding="utf-8") as archivo:
            for numero_linea, linea in enumerate(archivo, start=1):
                linea = linea.strip()
                if not linea:
                    continue
                try:
                    registro = json.loads(linea)
                except json.JSONDecodeError as exc:
                    warnings.warn(
                        f"Se omitió JSON inválido en {nombre_archivo}, "
                        f"línea {numero_linea}: {exc}",
                        RuntimeWarning,
                        stacklevel=2,
                    )
                    continue
                if isinstance(registro, dict):
                    registros.append(registro)
    except FileNotFoundError:
        return []
    return registros


def resumen_por_tipo(registros):
    """
    Cuenta cuántos registros hay de cada 'tipo'.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    registros (list): Lista de diccionarios leídos del JSONL.

    Salida:
    dict: Mapa {tipo: cantidad}.
    """
    conteo = {}
    for registro in registros:
        tipo = registro.get("tipo", registro.get("estado", "sin_tipo"))
        conteo[tipo] = conteo.get(tipo, 0) + 1

    return dict(sorted(conteo.items(), key=lambda item: (-item[1], str(item[0]))))


def calcular_porcentajes(conteos):
    """
    Calcula el porcentaje de cada tipo respecto del total de registros.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    conteos (dict): Cantidad de registros agrupada por tipo.

    Salida:
    dict: Porcentajes agrupados por tipo, con dos decimales.
    """
    total = sum(conteos.values())
    if total == 0:
        return {}
    return {
        tipo: round(cantidad * 100 / total, 2)
        for tipo, cantidad in conteos.items()
    }


def obtener_reportes():
    """
    Genera un diccionario con resúmenes para la vista HTML.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    Ninguno.

    Salida:
    dict: Conteos, bloqueados y últimos registros.
    """
    logs = leer_jsonl(ARCHIVO_LOG)
    inventario = leer_jsonl(ARCHIVO_INVENTARIO)
    bloqueados = [r for r in logs if r.get("estado") == "BLOQUEADO"]

    conteos_logs = resumen_por_tipo(logs)
    conteos_inventario = resumen_por_tipo(inventario)
    ips = [
        str(registro.get("ip", "")).strip().casefold()
        for registro in inventario
        if registro.get("ip")
    ]
    conteo_ips = Counter(ips)
    ip_duplicadas = sorted(ip for ip, cantidad in conteo_ips.items() if cantidad > 1)

    return {
        "total_logs": len(logs),
        "tipos_logs": conteos_logs,
        "porcentajes_tipos_logs": calcular_porcentajes(conteos_logs),
        "bloqueados": len(bloqueados),
        "total_inventario": len(inventario),
        "tipos_inventario": conteos_inventario,
        "porcentajes_tipos_inventario": calcular_porcentajes(conteos_inventario),
        "ips_duplicadas": ip_duplicadas,
        "ultimos_logs": list(reversed(logs[-5:])),
        "ultimos_inventario": list(reversed(inventario[-5:])),
        "ultimo_log": logs[-1] if logs else None,
        "ultimo_inventario": inventario[-1] if inventario else None,
    }

import ipaddress
import platform
import re
import socket
import subprocess
import uuid
from datetime import datetime, timezone

from Output import ARCHIVO_LOG, guardar_jsonl

try:
    import psutil
except ImportError:
    psutil = None


def validar_info_dispositivo(data):
    """
    Valida los campos principales de la información del dispositivo.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    data (dict): Información recopilada del dispositivo.

    Salida:
    dict: Los mismos datos si hostname, IP, MAC y sistema operativo son válidos.

    Excepciones:
    ValueError: Si un campo obligatorio no cumple con su formato esperado.
    """
    campos_obligatorios = ("hostname", "ip", "mac", "system")
    for campo in campos_obligatorios:
        valor = data.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"El campo {campo} está vacío o no es válido.")

    hostname = data["hostname"].strip()
    patron_hostname = (
        r"(?=.{1,253}\Z)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}"
        r"[A-Za-z0-9])?)(?:\.(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}"
        r"[A-Za-z0-9])?))*"
    )
    if not re.fullmatch(patron_hostname, hostname):
        raise ValueError("El hostname del dispositivo no es válido.")

    try:
        ip = ipaddress.ip_address(data["ip"].strip())
    except ValueError as exc:
        raise ValueError("La dirección IP del dispositivo no es válida.") from exc
    if ip.version != 4:
        raise ValueError("La dirección IP del dispositivo debe ser IPv4.")

    if not re.fullmatch(
        r"(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}",
        data["mac"].strip(),
    ):
        raise ValueError("La dirección MAC del dispositivo no es válida.")

    if not data["system"].strip():
        raise ValueError("El sistema operativo del dispositivo no es válido.")

    return data


def guardar_info_dispositivo(jsonl_file=ARCHIVO_LOG, campos=None):
    """
    Obtiene, valida y agrega información seleccionada del dispositivo a JSONL.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    jsonl_file (str): Ruta del archivo JSONL de destino.
    campos (list[str] | None): Campos que se guardarán, además de timestamp.

    Salida:
    dict: Registro validado y guardado en el archivo JSONL.

    Excepciones:
    ValueError: Si los datos recopilados o los campos seleccionados no son válidos.
    OSError: Si no se pudo guardar el registro.
    """
    data = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "hostname": socket.gethostname(),
        "fqdn": socket.getfqdn(),
        "ip": socket.gethostbyname(socket.gethostname()),
        "mac": ":".join(
            f"{(uuid.getnode() >> ele) & 0xff:02x}"
            for ele in range(40, -1, -8)
        ),
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "python_version": platform.python_version(),
    }

    if psutil:
        data.update({
            "cpu_count_logical": psutil.cpu_count(),
            "cpu_count_physical": psutil.cpu_count(logical=False),
            "memory_total": psutil.virtual_memory().total,
            "memory_available": psutil.virtual_memory().available,
            "disk_partitions": [
                {
                    "device": p.device,
                    "mountpoint": p.mountpoint,
                    "fstype": p.fstype,
                }
                for p in psutil.disk_partitions()
            ],
            "network_interfaces": {
                k: [str(addr.address) for addr in v]
                for k, v in psutil.net_if_addrs().items()
            },
        })

    validar_info_dispositivo(data)
    if campos is None:
        registro = data
    else:
        campos_permitidos = {"hostname", "ip", "mac", "system"}
        campos_seleccionados = set(campos)
        if not campos_seleccionados or not campos_seleccionados.issubset(
            campos_permitidos
        ):
            raise ValueError("Selecciona al menos un campo permitido para guardar.")
        registro = {
            "timestamp": data["timestamp"],
            **{campo: data[campo] for campo in campos_seleccionados},
        }

    if not guardar_jsonl(registro, jsonl_file):
        raise OSError("No se pudo guardar la información del dispositivo.")
    return registro


def guardar_comando_red(jsonl_file=ARCHIVO_LOG):
    """
    Ejecuta ipconfig o ifconfig dependiendo del sistema operativo
    y guarda la salida en JSONL.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    jsonl_file (str): Ruta del archivo JSONL de destino.

    Salida:
    dict: Diccionario con la salida del comando ejecutado o el error ocurrido.
    """
    sistema = platform.system()

    try:
        if sistema == "Windows":
            resultado = subprocess.run(
                ["ipconfig", "/all"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
            )
            salida = resultado.stdout
            comando = "ipconfig /all"
        else:
            resultado = subprocess.run(
                ["ifconfig"],
                capture_output=True,
                text=True,
            )
            salida = resultado.stdout
            comando = "ifconfig"

        data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "command": comando,
            "output": salida,
        }

        guardar_jsonl(data, jsonl_file)
        return data

    except Exception as e:
        error = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": str(e),
        }
        guardar_jsonl(error, jsonl_file)
        return error


leer_logs_bloqueados() 
mostrar_consola =False 

def leer_logs_bloqueados(nombre_archivo=ARCHIVO_LOG, mostrar_consola=False):
    """
    Lee un archivo JSONL y devuelve los eventos cuya red fue bloqueada.

    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29

    Parámetros:
    nombre_archivo (str): Nombre del archivo .jsonl a revisar.
    mostrar_consola (bool): Indica si se imprimen los resultados en consola.

    Salida:
    list: Lista de eventos bloqueados.
    """
    registros_bloqueados = []

    try:
        with open(nombre_archivo, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                if not linea:
                    continue
                evento = json.loads(linea)
                if evento.get("estado") == "BLOQUEADO":
                    registros_bloqueados.append(evento)
    except FileNotFoundError:
        if mostrar_consola:
            print(f"El archivo '{nombre_archivo}' no existe todavía.")
        return []

    if mostrar_consola:
        print("=== EVENTOS BLOQUEADOS ===")
        if not registros_bloqueados:
            print("No hay eventos bloqueados.")
        else:
            for evento in registros_bloqueados:
                print(evento)

    return registros_bloqueados
"""
Rutas Flask (equivalente al menú de consola).

Propósito:
Exponer en el navegador las mismas acciones del menú numerado,
usando formularios HTML en lugar de input()/print().

Solo hay 2 vistas HTML:
  - templates/dispositivos.html
  - templates/incidencias.html
"""

import os
from flask import Flask, flash, redirect, render_template, request, url_for

from MiDispositivo import guardar_comando_red, guardar_info_dispositivo
from configurar_ip import configurar_ip_simulada
from escanear_red import escanear_red
from generador_logs import (
    leer_logs_bloqueados,
    obtener_info_red,
    simular_trafico,
)
from incidencias import consultar_incidencias, registrar_incidencia
from inventario import ver_inventario
from reportes import obtener_reportes

app = Flask(__name__)
app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY", "integradora-utez-cambiar-en-produccion"
)


def crear_app():
    """
    Devuelve la aplicación Flask configurada.

    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29

    Parámetros:
    Ninguno.

    Salida:
    Flask: Instancia de la aplicación.
    """
    return app


@app.route("/")
def index():
    """
    Redirige a la vista principal de dispositivos.

    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29
    """
    return redirect(url_for("vista_dispositivos"))


@app.route("/dispositivos", methods=["GET", "POST"])
def vista_dispositivos():
    """
    Página HTML de dispositivos: info local, escaneo, inventario,
    configuración IP simulada, tráfico y reportes.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    Ninguno. Lee los formularios POST y parámetros de la solicitud Flask.

    Salida:
    Response: Redirección tras POST o página HTML de dispositivos.
    """
    if request.method == "POST":
        accion = request.form.get("accion", "")

        if accion == "guardar_dispositivo":
            try:
                guardar_info_dispositivo(
                    campos=request.form.getlist("campos_dispositivo")
                )
                resultado_comando = guardar_comando_red()
                if "error" in resultado_comando:
                    flash(
                        "La información del dispositivo se guardó, pero no se "
                        f"pudo obtener la configuración de red: "
                        f"{resultado_comando['error']}",
                        "warning",
                    )
                else:
                    flash(
                        "Información del dispositivo guardada en "
                        "Network_Logs.jsonl",
                        "ok",
                    )
            except (OSError, ValueError) as exc:
                flash(f"No se guardó la información del dispositivo: {exc}", "error")

        elif accion == "escanear":
            try:
                hosts = escanear_red(
                    request.form.get("cantidad", ""),
                    request.form.get("rango_red", ""),
                )
                flash(f"Escaneo simulado: {len(hosts)} host(s) guardados.", "ok")
            except (OSError, ValueError) as exc:
                flash(f"No se completó el escaneo simulado: {exc}", "error")

        elif accion == "configurar_ip":
            try:
                configurar_ip_simulada(
                    interfaz=request.form.get("interfaz", ""),
                    nueva_ip=request.form.get("nueva_ip", ""),
                    mascara=request.form.get("mascara", ""),
                    gateway=request.form.get("gateway", ""),
                )
                flash(
                    "Simulación de IP completada (NO se cambió la red real).",
                    "ok",
                )
            except (OSError, ValueError) as exc:
                flash(f"No se completó la simulación de IP: {exc}", "error")

        elif accion == "simular_trafico":
            try:
                cantidad = int(request.form.get("cantidad_eventos", "").strip())
            except ValueError:
                flash("La cantidad de eventos debe ser un número entero.", "error")
            else:
                if cantidad < 1:
                    flash("La cantidad de eventos debe ser mayor que cero.", "error")
                else:
                    simular_trafico(cantidad)
                    bloqueados = leer_logs_bloqueados(mostrar_consola=False)
                    flash(
                        f"Se generaron {cantidad} eventos. "
                        f"Bloqueados visibles: {len(bloqueados)}.",
                        "ok",
                    )

        return redirect(url_for("vista_dispositivos"))

    info_red = obtener_info_red()
    bloqueados = leer_logs_bloqueados(mostrar_consola=False)

    try:
        inventario = ver_inventario(
            buscar_ip=request.args.get("buscar_ip"),
            estado=request.args.get("estado_inventario"),
        )
    except ValueError as exc:
        flash(f"Filtro de inventario no válido: {exc}", "error")
        inventario = ver_inventario(buscar_ip=request.args.get("buscar_ip"))

    inventario_activos = sum(
        registro.get("estado") == "activo" for registro in ver_inventario()
    )
    reportes = obtener_reportes()

    return render_template(
        "dispositivos.html",
        info_red=info_red,
        inventario=inventario,
        inventario_activos=inventario_activos,
        reportes=reportes,
        bloqueados=bloqueados,
    )


@app.route("/incidencias", methods=["GET", "POST"])
def vista_incidencias():
    """
    Página HTML para registrar incidencias y filtrar el listado.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    Lee datos de formulario POST y filtros de la query string GET.

    Salida:
    Response: Redirección tras POST o página HTML de incidencias.
    """
    if request.method == "POST":
        try:
            incidencia = registrar_incidencia(
                titulo=request.form.get("titulo", ""),
                descripcion=request.form.get("descripcion", ""),
                estado=request.form.get("estado", "abierta"),
                ip_afectada=request.form.get("ip_afectada", ""),
                prioridad=request.form.get("prioridad", "media"),
            )
            flash(
                f"Incidencia {incidencia['id']} guardada en Network_Logs.jsonl",
                "ok",
            )
        except (OSError, ValueError) as exc:
            flash(f"No se guardó la incidencia: {exc}", "error")
        return redirect(url_for("vista_incidencias"))

    estado = request.args.get("estado", "")
    palabra_clave = request.args.get("buscar", "")
    try:
        lista = consultar_incidencias(estado=estado, palabra_clave=palabra_clave)
    except ValueError as exc:
        flash(f"Filtro de incidencias no válido: {exc}", "error")
        estado = ""
        lista = consultar_incidencias(palabra_clave=palabra_clave)
    return render_template(
        "incidencias.html",
        incidencias=lista,
        estado_seleccionado=estado,
        palabra_clave=palabra_clave,
    )