import pandas as pd
from analytics import calculate_time_analytics

def test_per_user_delta_isolation():
    print("--- Probando aislamiento de deltas por Usuario ---")

    # Dos usuarios trabajando en paralelo el mismo día
    # ycabrera: 10:00:00 y 10:04:13 -> Delta real = 253 seg (4m 13s)
    # spazni:   10:00:10 y 10:05:10 -> Delta real = 300 seg (5m 0s)
    
    mock_data = pd.DataFrame([
        {"Fecha_Inicio": "2026-05-20 10:00:00", "Usuario": "ycabrera"},
        {"Fecha_Inicio": "2026-05-20 10:00:10", "Usuario": "spazni"},
        {"Fecha_Inicio": "2026-05-20 10:04:13", "Usuario": "ycabrera"},
        {"Fecha_Inicio": "2026-05-20 10:05:10", "Usuario": "spazni"}
    ])

    res = calculate_time_analytics(mock_data)

    print("\nRendimiento por usuario obtenido:")
    for u in res["user_performance"]:
        print(f"Usuario: {u['usuario']} | Promedio: {u['avg_time_str']} ({u['avg_minutes']} min)")

    ycabrera_perf = next((u for u in res["user_performance"] if u["usuario"] == "ycabrera"), None)
    assert ycabrera_perf is not None, "Debería incluir a ycabrera"
    assert ycabrera_perf["avg_time_str"] == "4m 13s", f"El promedio de ycabrera debería ser 4m 13s, obtenido: {ycabrera_perf['avg_time_str']}"

    print("\n✅ Prueba de aislamiento por usuario pasada exitosamente.")

if __name__ == '__main__':
    test_per_user_delta_isolation()
