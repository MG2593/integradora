"""
Configuración de IP del dispositivo (versión Flask).

Propósito:
Permitir practicar el flujo de cambio de dirección IP.
IMPORTANTE: en este proyecto SOLO se SIMULA el cambio.
Los datos se capturan desde un formulario HTML.

==============================================================================
ADVERTENCIA DE SEGURIDAD / LABORATORIO
------------------------------------------------------------------------------
NO ejecutes comandos reales de cambio de IP, máscara o gateway en las
computadoras del laboratorio. Eso puede romper la conectividad del aula,
afectar a otros alumnos y violar las políticas institucionales.

Este módulo SOLO puede usarse con cambios REALES en:
  - Tu propia computadora personal
  - Una máquina virtual de práctica que TÚ controles
  - Un entorno autorizado explícitamente por el docente

En clase: usa únicamente la función configurar_ip_simulada().
==============================================================================
"""

import ipaddress
import socket
from datetime import datetime

from Output import ARCHIVO_LOG, guardar_en_inventario, guardar_jsonl


def _ejemplo_cambio_real_comentado():
    """
    Referencia COMENTADA de cómo se cambiaría la IP en Windows.

    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29

    Parámetros:
    Ninguno.

    Salida:
    None
    """
    # ----------------------------------------------------------------------
    # COMANDO REAL (NO DESCOMENTAR EN LABORATORIO)
    # Solo para equipos propios / VM personal.
    #
    # import subprocess
    #
    # interfaz = "Ethernet"
    # nueva_ip = "192.168.1.50"
    # mascara = "255.255.255.0"
    # gateway = "192.168.1.1"
    #
    # subprocess.run([
    #     "netsh", "interface", "ip", "set", "address",
    #     f"name={interfaz}", "static", nueva_ip, mascara, gateway
    # ], check=True)
    # ----------------------------------------------------------------------
    pass


def configurar_ip_simulada(
    interfaz="Ethernet",
    nueva_ip="192.168.1.50",
    mascara="255.255.255.0",
    gateway="192.168.1.1",
):
    """
    Simula el proceso de cambiar la IP con datos del formulario HTML
    y registra el intento en Network_Logs.jsonl.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    interfaz (str): Nombre del adaptador de red.
    nueva_ip (str): Dirección IP simulada.
    mascara (str): Máscara de subred.
    gateway (str): Puerta de enlace.

    Salida:
    dict: Registro del cambio simulado.

    Excepciones:
    ValueError: Si la interfaz o alguna dirección IPv4 no es válida.
    OSError: Si no se pudo guardar el registro en los archivos JSONL.
    """
    interfaz = (interfaz or "").strip()
    nueva_ip = (nueva_ip or "").strip()
    mascara = (mascara or "").strip()
    gateway = (gateway or "").strip()
    if not interfaz:
        raise ValueError("El nombre de interfaz es obligatorio.")

    try:
        direccion_ip = ipaddress.IPv4Address(nueva_ip)
    except ipaddress.AddressValueError as exc:
        raise ValueError("La nueva dirección debe tener formato IPv4 válido.") from exc

    try:
        ipaddress.IPv4Address(mascara)
        red = ipaddress.IPv4Network(f"0.0.0.0/{mascara}")
    except (ipaddress.AddressValueError, ipaddress.NetmaskValueError) as exc:
        raise ValueError("La máscara de subred IPv4 no es válida.") from exc

    try:
        direccion_gateway = ipaddress.IPv4Address(gateway)
    except ipaddress.AddressValueError as exc:
        raise ValueError("La dirección del gateway debe ser IPv4 válida.") from exc

    _ejemplo_cambio_real_comentado()

    registro = {
        "timestamp": datetime.now().isoformat(),
        "tipo": "configuracion_ip_simulada",
        "interfaz": interfaz,
        "hostname": socket.gethostname(),
        "ip": str(direccion_ip),
        "mascara": str(red.netmask),
        "gateway": str(direccion_gateway),
        "resultado": "simulado",
        "aviso": "No ejecutar en equipos del laboratorio",
        "pasos": [
            f"Seleccionando interfaz: {interfaz}",
            f"Asignando IP estática: {direccion_ip}",
            f"Aplicando máscara: {red.netmask}",
            f"Configurando gateway: {direccion_gateway}",
        ],
    }

    if not guardar_jsonl(registro, ARCHIVO_LOG):
        raise OSError("No se pudo guardar el registro de configuración simulada.")
    resumen_inventario = {
        "timestamp": registro["timestamp"],
        "tipo": "configuracion_ip_simulada",
        "hostname": registro["hostname"],
        "ip": registro["ip"],
        "estado": "simulado",
    }
    if not guardar_en_inventario(resumen_inventario):
        raise OSError("No se pudo guardar el resumen en el inventario.")
    return registro
