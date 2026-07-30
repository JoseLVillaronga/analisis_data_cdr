import pandas as pd
from analytics import calculate_time_analytics

def test_option_a_intraday_deltas():
    print("--- Probando Opción A: Deltas de sesión continua Intra-Día ---")

    # Día 1: 2 registros -> 1 delta intra-día de 15 min (900s)
    # Cambio de día: omitido (inter-día)
    # Día 2: 2 registros -> 1 delta intra-día de 30 min (1800s)
    mock_data = pd.DataFrame([
        {"Fecha_Inicio": "2026-05-20 17:30:00", "Usuario": "ycabrera"},
        {"Fecha_Inicio": "2026-05-20 17:45:00", "Usuario": "ycabrera"},
        {"Fecha_Inicio": "2026-05-21 08:15:00", "Usuario": "ycabrera"},
        {"Fecha_Inicio": "2026-05-21 08:45:00", "Usuario": "ycabrera"}
    ])

    res = calculate_time_analytics(mock_data)

    print("Resultado del análisis (Opción A):")
    print("Total registros:", res["total_items"])
    print("Total deltas intra-día:", res["total_deltas"])
    print("Tiempo Promedio:", res["avg_time_str"])
    print("Mediana:", res["median_time_str"])
    print("Mínimo:", res["min_time_str"])
    print("Máximo:", res["max_time_str"])

    assert res["total_deltas"] == 2, f"Deberían ser 2 deltas intra-día, obtenidos: {res['total_deltas']}"
    assert res["avg_time_seconds"] == 1350.0, f"Promedio debería ser 1350 seg (22m 30s), obtenido: {res['avg_time_seconds']}"

    print("✅ Prueba de Opción A intra-día pasada exitosamente.")

if __name__ == '__main__':
    test_option_a_intraday_deltas()
