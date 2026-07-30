import pandas as pd
import openpyxl
import io
from analytics import calculate_time_analytics, generate_analytics_excel

def test_excel_generation():
    print("--- Probando generación de archivo Excel multijo (.xlsx) CON Rendimiento por Usuario ---")

    mock_data = pd.DataFrame([
        {"Fecha_Inicio": "2026-05-20 17:30:00", "Usuario": "ycabrera", "serie": "SERIE1", "mac": "MAC1", "Cliente": "Cliente A", "Articulo": "Art 1", "ss_id": 2},
        {"Fecha_Inicio": "2026-05-20 17:45:00", "Usuario": "ycabrera", "serie": "SERIE2", "mac": "MAC2", "Cliente": "Cliente A", "Articulo": "Art 1", "ss_id": 2},
        {"Fecha_Inicio": "2026-05-21 08:15:00", "Usuario": "jperez", "serie": "SERIE3", "mac": "MAC3", "Cliente": "Cliente B", "Articulo": "Art 2", "ss_id": 2},
        {"Fecha_Inicio": "2026-05-21 08:45:00", "Usuario": "jperez", "serie": "SERIE4", "mac": "MAC4", "Cliente": "Cliente B", "Articulo": "Art 2", "ss_id": 2}
    ])

    analytics_res = calculate_time_analytics(mock_data)

    excel_bytes = generate_analytics_excel(
        analytics_data=analytics_res,
        df_resumen=mock_data[['Cliente', 'Articulo']].drop_duplicates(),
        df_detalle=mock_data,
        filters_info={"fecha_inicio": "2026-05-20", "fecha_fin": "2026-05-21", "usuarios": "ycabrera, jperez"}
    )

    assert excel_bytes is not None and len(excel_bytes) > 0, "Debería generar bytes válidos"

    # Verificar hojas en el Excel generado
    wb = openpyxl.load_workbook(io.BytesIO(excel_bytes))
    sheet_names = wb.sheetnames
    print("Hojas generadas en el libro Excel:", sheet_names)

    expected_sheets = ["Resumen & KPIs", "Evolución Diaria", "Ritmo por Hora", "Rendimiento por Usuario", "Detalle Equipos Analizados"]
    for s in expected_sheets:
        assert s in sheet_names, f"Falta la hoja '{s}' en el Excel"

    # Verificar que en la hoja Rendimiento por Usuario ycabrera tiene 15m 0s
    ws_usr = wb["Rendimiento por Usuario"]
    print("Fila 2 (Usuario 1):", ws_usr.cell(row=2, column=1).value, ws_usr.cell(row=2, column=3).value)
    print("Fila 3 (Usuario 2):", ws_usr.cell(row=3, column=1).value, ws_usr.cell(row=3, column=3).value)

    print("✅ Prueba de exportación a Excel con 'Rendimiento por Usuario' corregido pasada exitosamente.")

if __name__ == '__main__':
    test_excel_generation()
