from menu import crear_app


def main():
    """
    Punto de entrada del proyecto Flask. Solo importa y arranca la app.

    Autor: Miguel Federico Fragoso Corona
    Fecha: 2026-11-29

    Parámetros:
    Ninguno.

    Salida:
    None
    """
    app = crear_app()
    app.run(debug=False, port=5000)


if __name__ == "__main__":
    main()
