"""
Gestión de incidencias de red (versión Flask).

Propósito:
Registrar y consultar incidencias. La captura de datos se hace en
templates/incidencias.html (ya no se usa XML).
"""

import json
import ipaddress
import uuid
from datetime import datetime

from Output import ARCHIVO_LOG, guardar_jsonl


ESTADOS_PERMITIDOS = {"abierta", "en_proceso", "cerrada"}
PRIORIDADES_PERMITIDAS = {"baja", "media", "alta"}


def registrar_incidencia(
    titulo="",
    descripcion="",
    estado="abierta",
    ip_afectada="",
    prioridad="media",
):
    """
    Guarda una incidencia con datos provenientes del formulario HTML.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    titulo (str): Título corto de la incidencia.
    descripcion (str): Detalle de lo ocurrido.
    estado (str): abierta | en_proceso | cerrada.
    ip_afectada (str): IP del equipo relacionado.
    prioridad (str): baja | media | alta.

    Salida:
    dict: Incidencia registrada.

    Excepciones:
    ValueError: Si los campos obligatorios, el estado, la prioridad o la IP no son válidos.
    OSError: Si no se pudo guardar la incidencia.
    """
    titulo = (titulo or "").strip()
    descripcion = (descripcion or "").strip()
    estado = (estado or "").strip().lower()
    ip_afectada = (ip_afectada or "").strip()
    prioridad = (prioridad or "").strip().lower()

    if not titulo:
        raise ValueError("El título de la incidencia es obligatorio.")
    if not descripcion:
        raise ValueError("La descripción de la incidencia es obligatoria.")
    if estado not in ESTADOS_PERMITIDOS:
        raise ValueError("El estado debe ser abierta, en_proceso o cerrada.")
    if prioridad not in PRIORIDADES_PERMITIDAS:
        raise ValueError("La prioridad debe ser baja, media o alta.")
    if ip_afectada:
        try:
            ip = ipaddress.ip_address(ip_afectada)
        except ValueError as exc:
            raise ValueError("La IP afectada no tiene un formato válido.") from exc
        if ip.version != 4:
            raise ValueError("La IP afectada debe ser IPv4.")

    incidencia = {
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now().isoformat(),
        "tipo": "incidencia",
        "titulo": titulo,
        "descripcion": descripcion,
        "estado": estado,
        "ip_afectada": ip_afectada,
        "prioridad": prioridad,
    }

    if not guardar_jsonl(incidencia, ARCHIVO_LOG):
        raise OSError("No se pudo guardar la incidencia.")
    return incidencia


def consultar_incidencias(estado=None, palabra_clave=None):
    """
    Lee incidencias y filtra opcionalmente por estado y título.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    estado (str | None): Estado permitido por el que se desea filtrar.
    palabra_clave (str | None): Texto buscado en el título.

    Salida:
    list: Incidencias encontradas.

    Excepciones:
    ValueError: Si el estado solicitado no es válido.
    """
    estado = (estado or "").strip().lower()
    if estado and estado not in ESTADOS_PERMITIDOS:
        raise ValueError("El estado solicitado no es válido.")
    busqueda = (palabra_clave or "").strip().casefold()
    encontradas = []

    try:
        with open(ARCHIVO_LOG, "r", encoding="utf-8") as archivo:
            for numero_linea, linea in enumerate(archivo, start=1):
                linea = linea.strip()
                if not linea:
                    continue
                try:
                    registro = json.loads(linea)
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        f"JSON inválido en Network_Logs.jsonl, línea {numero_linea}."
                    ) from exc
                if (
                    registro.get("tipo") == "incidencia"
                    and (not estado or registro.get("estado") == estado)
                    and (
                        not busqueda
                        or busqueda in str(registro.get("titulo", "")).casefold()
                    )
                ):
                    encontradas.append(registro)
    except FileNotFoundError:
        return []

    return encontradas
