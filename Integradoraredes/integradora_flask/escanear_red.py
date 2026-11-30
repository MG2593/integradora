"""
Escaneo / mapeo de red (versión Flask).

Propósito:
Descubrir hosts en la red local (de forma simulada o real) y registrar
los resultados en Inventario_Red.jsonl a través de Output.py.
Los datos se muestran en HTML, no en consola.
"""

import ipaddress
import random
from datetime import datetime

from Output import guardar_en_inventario


def generar_host_simulado(indice, direccion_ip):
    """
    Crea un diccionario completo con datos ficticios de un host de red.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    indice (int): Número de host dentro del escaneo actual.
    direccion_ip (str): Dirección IPv4 asignada dentro de la red escaneada.

    Salida:
    dict: Datos simulados del host descubierto.
    """
    return {
        "timestamp": datetime.now().isoformat(),
        "tipo": "host_descubierto",
        "indice": indice,
        "ip": direccion_ip,
        "mac": ":".join(f"{random.randrange(256):02x}" for _ in range(6)),
        "hostname": f"host-{indice}",
        "puerto_abierto": random.choice([22, 53, 80, 443, 8080]),
        "latencia_ms": random.randint(1, 250),
        "estado": random.choice(["activo", "inactivo"]),
    }


def escanear_red(cantidad=3, rango_red="192.168.1.0/24"):
    """
    Valida un rango IPv4, simula hosts y guarda cada hallazgo en inventario.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    cantidad (int): Número de hosts a simular (viene del formulario HTML).
    rango_red (str): Red IPv4 en notación CIDR.

    Salida:
    list: Lista de hosts "descubiertos" en esta ejecución.

    Excepciones:
    ValueError: Si cantidad o rango_red no son válidos.
    OSError: Si no se pudo guardar un host en el inventario.
    """
    try:
        cantidad = int(cantidad)
    except (TypeError, ValueError) as exc:
        raise ValueError("La cantidad de hosts debe ser un entero.") from exc
    if cantidad < 1:
        raise ValueError("La cantidad de hosts debe ser mayor que cero.")

    try:
        red = ipaddress.ip_network(rango_red, strict=False)
    except ValueError as exc:
        raise ValueError("El rango debe ser una red IPv4 válida en formato CIDR.") from exc
    if red.version != 4:
        raise ValueError("El rango de red debe usar IPv4.")

    inicio = int(red.network_address)
    fin = int(red.broadcast_address)
    if red.prefixlen <= 30:
        inicio += 1
        fin -= 1
    direcciones_disponibles = fin - inicio + 1
    if cantidad > direcciones_disponibles:
        raise ValueError(
            f"El rango solo contiene {direcciones_disponibles} direcciones utilizables."
        )

    direcciones = random.sample(range(inicio, fin + 1), cantidad)

    hosts = []
    for indice, direccion in enumerate(direcciones, start=1):
        host = generar_host_simulado(indice, str(ipaddress.IPv4Address(direccion)))
        hosts.append(host)
        if not guardar_en_inventario(host):
            raise OSError(f"No se pudo guardar el host {host['ip']} en el inventario.")

    return hosts
