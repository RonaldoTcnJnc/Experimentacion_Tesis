def requirements_matrix():
    import pandas as pd
    rows = [
        ["REQ-01", "Ingesta y validación", "Casos y trazabilidad", "Sí"],
        ["REQ-02", "Depuración y preparación", "100 % con estado", "Sí"],
        ["REQ-03", "DBSCAN y selección", "Configuraciones y mapa", "Sí"],
        ["REQ-04", "HDBSCAN comparativo", "Tabla y mapa", "Sí"],
        ["REQ-05", "Monte Carlo", "Contraste y tabla", "Sí"],
        ["REQ-06", "Análisis temporal", "Chi-cuadrado y V", "Sí"],
        ["REQ-07", "Sensibilidad", "Cuatro variantes", "Sí"],
        ["REQ-08", "Reproducibilidad", "Dos ejecuciones", "Sí"],
    ]
    return pd.DataFrame(rows, columns=["requisito", "componente", "prueba", "cumplido"])
