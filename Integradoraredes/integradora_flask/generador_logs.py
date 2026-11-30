import json
import random
import re
import socket
import subprocess
import platform
from datetime import datetime

from Output import ARCHIVO_LOG, guardar_jsonl


def obtener_ip_local():
    """
    Obtiene la dirección IP local del equipo actual.

    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29

    Parámetros:
    Ninguno.

    Salida:
    str: Dirección IP local activa del equipo.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"


def obtener_gateway_red():
    """
    Obtiene la puerta de enlace predeterminada del sistema.

    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29

    Parámetros:
    Ninguno.

    Salida:
    str: Dirección IP del gateway o 'No disponible'.
    """
    sistema = platform.system().lower()

    try:
        if sistema == "darwin":
            salida = subprocess.check_output(
                ["route", "-n", "get", "default"],
                text=True,
                stderr=subprocess.STDOUT,
            )
            coincidencia = re.search(r"gateway:\s+([0-9.]+)", salida)
            if coincidencia:
                return coincidencia.group(1)

        elif sistema == "linux":
            for comando in (["ip", "route", "show", "default"], ["route", "-n"]):
                try:
                    salida = subprocess.check_output(
                        comando, text=True, stderr=subprocess.STDOUT
                    )
                    coincidencia = re.search(
                        r"(?:default|0\.0\.0\.0)\s+([0-9.]+)", salida
                    )
                    if coincidencia:
                        return coincidencia.group(1)
                except Exception:
                    continue

        elif sistema == "windows":
            salida = subprocess.check_output(
                ["ipconfig"], text=True, stderr=subprocess.STDOUT
            )
            coincidencia = re.search(
                r"Predeterminado.*?:\s*([0-9.]+)", salida, re.IGNORECASE
            )
            if coincidencia:
                return coincidencia.group(1)
    except Exception:
        pass

    return "No disponible"


def obtener_mac_red():
    """
    Obtiene la dirección MAC de la interfaz de red principal.

    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29

    Parámetros:
    Ninguno.

    Salida:
    str: Dirección MAC de la red o 'No disponible'.
    """
    sistema = platform.system().lower()

    try:
        if sistema == "darwin":
            salida = subprocess.check_output(
                ["ifconfig", "-a"], text=True, stderr=subprocess.STDOUT
            )
            coincidencia = re.search(r"ether\s+([0-9A-Fa-f:]+)", salida)
            if coincidencia:
                return coincidencia.group(1)

        elif sistema == "linux":
            salida = subprocess.check_output(
                ["ip", "link"], text=True, stderr=subprocess.STDOUT
            )
            coincidencia = re.search(r"link/ether\s+([0-9A-Fa-f:]+)", salida)
            if coincidencia:
                return coincidencia.group(1)

        elif sistema == "windows":
            salida = subprocess.check_output(
                ["ipconfig", "/all"], text=True, stderr=subprocess.STDOUT
            )
            coincidencia = re.search(
                r"Direcci[oó]n\s+f[ií]sica.*?:\s*([0-9A-Fa-f-]+)", salida
            )
            if coincidencia:
                return coincidencia.group(1)
    except Exception:
        pass

    return "No disponible"


def obtener_info_red():
    """
    Reúne la información de red más relevante del equipo.

    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29

    Parámetros:
    Ninguno.

    Salida:
    dict: Diccionario con hostname, IP local, gateway y MAC.
    """
    return {
        "hostname": socket.gethostname(),
        "ip_local": obtener_ip_local(),
        "gateway": obtener_gateway_red(),
        "mac_address": obtener_mac_red(),
        "sistema_operativo": platform.system(),
        "version_sistema": platform.release(),
    }


def mostrar_info_red():
    """
    Muestra en pantalla la información técnica de la red del equipo.

    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29

    Parámetros:
    Ninguno.

    Salida:
    dict: Información válida de red mostrada en consola.
    """
    info = obtener_info_red()
    print("=== INFORMACIÓN DE RED ===")
    for clave, valor in info.items():
        print(f"{clave}: {valor}")
    return info


def generar_ip():
    """
    Genera una dirección IPv4 aleatoria.

    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29

    Parámetros:
    Ninguno.

    Salida:
    str: Dirección IP ficticia en formato "X.X.X.X".
    """
    return (
        f"{random.randint(1, 223)}.{random.randint(0, 255)}."
        f"{random.randint(0, 255)}.{random.randint(1, 254)}"
    )


def crear_evento_red(ip_origen, ip_destino):
    """
    Crea un diccionario que representa un evento de red con datos simulados.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    ip_origen (str): Dirección IP de la máquina que envía los datos.
    ip_destino (str): Dirección IP del servidor o equipo de destino.

    Salida:
    dict: Diccionario con la información detallada del evento registrado.
    """
    puertos_comunes = [80, 443, 22, 53, 8080]
    estados = ["PERMITIDO", "BLOQUEADO", "SOSPECHOSO"]
    protocolos = ["TCP", "UDP"]

    evento = {
        "timestamp": datetime.now().isoformat(),
        "ip_origen": ip_origen,
        "ip_destino": ip_destino,
        "puerto_destino": random.choice(puertos_comunes),
        "protocolo": random.choice(protocolos),
        "bytes_enviados": random.randint(64, 4096),
        "latencia_ms": random.randint(1, 250),
        "estado": random.choice(estados),
    }
    return evento


def guardar_log_jsonl(evento, nombre_archivo=ARCHIVO_LOG):
    """
    Convierte un diccionario de evento en una línea JSON y la añade al archivo.

    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29

    Parámetros:
    evento (dict): Diccionario con el evento que se va a registrar.
    nombre_archivo (str): Nombre del archivo .jsonl donde se guardará.

    Salida:
    bool: True si la escritura fue exitosa, False en caso de error.
    """
    return guardar_jsonl(evento, nombre_archivo)


def simular_trafico(cantidad_eventos):
    """
    Coordina la generación y guardado de múltiples eventos de tráfico de red.

    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29

    Parámetros:
    cantidad_eventos (int): Número de registros que se desean generar.

    Salida:
    None
    """
    print(f"Iniciando simulación de {cantidad_eventos} eventos de red...")

    for _ in range(cantidad_eventos):
        ip_src = generar_ip()
        ip_dst = "192.168.1.1"

        evento = crear_evento_red(ip_src, ip_dst)
        guardar_log_jsonl(evento)

    print(f"¡Simulación completada! Se guardaron los registros en '{ARCHIVO_LOG}'.")


def leer_logs_bloqueados(nombre_archivo=ARCHIVO_LOG):
    """
    Lee un archivo JSONL y muestra los eventos cuya red fue bloqueada.

    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29

    Parámetros:
    nombre_archivo (str): Nombre del archivo .jsonl a revisar.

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
        print(f"El archivo '{nombre_archivo}' no existe todavía.")
        return []

    print("=== EVENTOS BLOQUEADOS ===")
    if not registros_bloqueados:
        print("No hay eventos bloqueados.")
    else:
        for evento in registros_bloqueados:
            print(evento)

    return registros_bloqueados
