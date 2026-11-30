import ipaddress
import platform
import re
import socket
import subprocess
import uuid
from datetime import datetime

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
        "timestamp": datetime.utcnow().isoformat(),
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
            "timestamp": datetime.utcnow().isoformat(),
            "command": comando,
            "output": salida,
        }

        guardar_jsonl(data, jsonl_file)
        return data

    except Exception as e:
        error = {
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e),
        }
        guardar_jsonl(error, jsonl_file)
        return error
