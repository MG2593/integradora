"""
Rutas Flask (equivalente al menú de consola).

Propósito:
Exponer en el navegador las mismas acciones del menú numerado,
usando formularios HTML en lugar de input()/print().

Solo hay 2 vistas HTML:
  - templates/dispositivos.html
  - templates/incidencias.html
"""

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
app.secret_key = "integradora-utez-cambiar-en-produccion"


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
    mensaje = None
    info_red = obtener_info_red()
    info_dispositivo = None
    hosts = []
    resultado_ip = None
    bloqueados = leer_logs_bloqueados()

    if request.method == "POST":
        accion = request.form.get("accion", "")

        if accion == "guardar_dispositivo":
            try:
                info_dispositivo = guardar_info_dispositivo(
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
                resultado_ip = configurar_ip_simulada(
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
                    bloqueados = leer_logs_bloqueados()
                    flash(
                        f"Se generaron {cantidad} eventos. "
                        f"Bloqueados visibles: {len(bloqueados)}.",
                        "ok",
                    )

        return redirect(url_for("vista_dispositivos"))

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
        info_dispositivo=info_dispositivo,
        inventario=inventario,
        inventario_activos=inventario_activos,
        reportes=reportes,
        hosts=hosts,
        resultado_ip=resultado_ip,
        bloqueados=bloqueados,
        mensaje=mensaje,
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
