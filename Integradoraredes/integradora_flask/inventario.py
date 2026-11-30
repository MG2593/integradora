"""
Inventario de dispositivos descubiertos (versión Flask).

Propósito:
Leer Inventario_Red.jsonl y devolver los datos para mostrarlos
en templates/dispositivos.html.
"""

import json
from collections import Counter

from Output import ARCHIVO_INVENTARIO


def leer_inventario(nombre_archivo=ARCHIVO_INVENTARIO):
    """
    Lee los hosts descubiertos, ordena por IP y marca las IP duplicadas.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    nombre_archivo (str): Ruta del archivo Inventario_Red.jsonl.

    Salida:
    list: Hosts descubiertos ordenados por IP con indicador de duplicado.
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
                    raise ValueError(
                        f"JSON inválido en {nombre_archivo}, línea {numero_linea}."
                    ) from exc
                if registro.get("tipo") == "host_descubierto":
                    registros.append(registro)
    except FileNotFoundError:
        return []

    conteo_ip = Counter(
        str(registro.get("ip", "")).strip().casefold()
        for registro in registros
        if registro.get("ip")
    )
    for registro in registros:
        ip = str(registro.get("ip", "")).strip().casefold()
        registro["duplicado"] = bool(ip and conteo_ip[ip] > 1)

    registros.sort(key=lambda registro: str(registro.get("ip", "")).casefold())
    return registros


def ver_inventario(buscar_ip=None, estado=None):
    """
    Filtra el inventario de hosts por coincidencia de IP y estado.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    buscar_ip (str | None): Texto que debe aparecer en la IP.
    estado (str | None): Estado exacto del host ("activo" o "inactivo").

    Salida:
    list: Hosts que cumplen los filtros solicitados.

    Excepciones:
    ValueError: Si estado no es "activo", "inactivo" o None.
    """
    estado = (estado or "").strip().lower()
    if estado and estado not in {"activo", "inactivo"}:
        raise ValueError("El estado debe ser activo o inactivo.")

    busqueda = (buscar_ip or "").strip().casefold()
    registros = leer_inventario()
    return [
        registro
        for registro in registros
        if (not busqueda or busqueda in str(registro.get("ip", "")).casefold())
        and (not estado or str(registro.get("estado", "")).casefold() == estado)
    ]
