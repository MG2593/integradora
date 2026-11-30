"""
Módulo de salida de archivos.

Propósito:
Centralizar la creación y escritura de archivos JSONL del proyecto.
Ningún otro script debe abrir/escribir .jsonl directamente: usa las
funciones de este módulo.
"""

import json
import os

# ==========================================
# Configuración Global
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

ARCHIVO_LOG = os.path.join(BASE_DIR, "Network_Logs.jsonl")
ARCHIVO_INVENTARIO = os.path.join(BASE_DIR, "Inventario_Red.jsonl")


def guardar_jsonl(registro, nombre_archivo=ARCHIVO_LOG):
    """
    Crea el archivo JSONL si no existe y agrega un registro en una línea.

    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29

    Parámetros:
    registro (dict): Datos que se van a guardar.
    nombre_archivo (str): Ruta del archivo .jsonl de destino.

    Salida:
    bool: True si la escritura fue exitosa, False en caso de error.
    """
    try:
        with open(nombre_archivo, "a", encoding="utf-8") as archivo:
            archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
        return True
    except Exception as e:
        print(f"Error al guardar el log: {e}")
        return False


def guardar_en_inventario(registro):
    """
    Guarda un registro en Inventario_Red.jsonl.
    
    Autor: Miguel Federico Fragoso Corona
    Fecha de creación: 2026-11-29

    Parámetros:
    registro (dict): Datos del dispositivo o host descubierto.

    Salida:
    bool: True si la escritura fue exitosa, False en caso de error.
    """
    return guardar_jsonl(registro, ARCHIVO_INVENTARIO)
