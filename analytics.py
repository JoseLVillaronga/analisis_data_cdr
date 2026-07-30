import pandas as pd
import numpy as np
import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

def format_seconds(seconds: float) -> str:
    """Convierte segundos a un string legible ej: '4m 25s' o '1h 12m 05s'."""
    if pd.isna(seconds) or seconds is None or seconds < 0:
        return "N/A"
    
    total_seconds = int(round(seconds))
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    
    if hours > 0:
        return f"{hours}h {minutes}m {secs}s"
    elif minutes > 0:
        return f"{minutes}m {secs}s"
    else:
        return f"{secs}s"

def calculate_time_analytics(df_detalle: pd.DataFrame, work_start_hour: int = 8, work_end_hour: int = 18):
    """
    Calcula el tiempo promedio entre equipos procesados de forma continua (Opción A: Intra-Día por Usuario).
    
    Regla de la Opción A (Por Usuario):
      - Se agrupan los eventos POR USUARIO y se calculan únicamente los deltas entre registros consecutivos
        de ESE MISMO USUARIO DENTRO DEL MISMO DÍA HÁBIL.
      - Evita que eventos de distintos técnicos trabajando en paralelo se solapen y distorsionen el tiempo promedio.
      - Se omiten los deltas que conectan el último registro de un día con el primero del día siguiente.
    """
    if df_detalle is None or df_detalle.empty or 'Fecha_Inicio' not in df_detalle.columns:
        return {
            "has_data": False,
            "total_items": 0,
            "avg_time_str": "0s",
            "median_time_str": "0s",
            "min_time_str": "0s",
            "max_time_str": "0s",
            "daily_evolution": [],
            "hourly_volume": [],
            "user_performance": []
        }

    # Copia y conversión a datetime
    df = df_detalle.copy()
    df['Fecha_Inicio'] = pd.to_datetime(df['Fecha_Inicio'])
    df = df.sort_values('Fecha_Inicio').reset_index(drop=True)

    deltas_list = []
    df['delta_sec'] = np.nan

    # Calcular deltas consecutivos POR USUARIO para evitar solapamientos entre técnicos en paralelo
    if 'Usuario' in df.columns and df['Usuario'].nunique() > 0:
        for user_name, user_group in df.groupby('Usuario'):
            user_group = user_group.sort_values('Fecha_Inicio')
            timestamps = user_group['Fecha_Inicio'].values
            indices = user_group.index.values

            for i in range(1, len(timestamps)):
                t_prev = pd.to_datetime(timestamps[i - 1])
                t_curr = pd.to_datetime(timestamps[i])

                # Mismo día calendario y día hábil (Lunes a Viernes)
                if t_prev.date() == t_curr.date() and t_curr.weekday() < 5:
                    sec = (t_curr - t_prev).total_seconds()
                    if sec >= 0:
                        deltas_list.append(sec)
                        df.loc[indices[i], 'delta_sec'] = sec
    else:
        timestamps = df['Fecha_Inicio']
        for i in range(1, len(timestamps)):
            t_prev = timestamps[i - 1]
            t_curr = timestamps[i]
            if t_prev.date() == t_curr.date() and t_curr.weekday() < 5:
                sec = (t_curr - t_prev).total_seconds()
                if sec >= 0:
                    deltas_list.append(sec)
                    df.loc[i, 'delta_sec'] = sec

    df_deltas = pd.Series(deltas_list) if deltas_list else pd.Series(dtype=float)

    if df_deltas.empty or len(df_deltas) == 0:
        return {
            "has_data": True,
            "total_items": len(df),
            "total_deltas": 0,
            "avg_time_str": "N/A (Sin pares intra-día)",
            "median_time_str": "N/A",
            "min_time_str": "N/A",
            "max_time_str": "N/A",
            "daily_evolution": [],
            "hourly_volume": [],
            "user_performance": []
        }

    # Métricas globales intra-día por usuario
    avg_sec = float(df_deltas.mean())
    median_sec = float(df_deltas.median())
    min_sec = float(df_deltas.min())
    max_sec = float(df_deltas.max())

    # --- 1. Evolución Diaria (Tiempo Promedio Intra-Día en minutos por Día Hábil) ---
    df['fecha_str'] = df['Fecha_Inicio'].dt.strftime('%Y-%m-%d')
    df['weekday'] = df['Fecha_Inicio'].dt.weekday
    
    df_valid_deltas = df[df['delta_sec'].notna() & (df['weekday'] < 5)]

    daily_grp = df_valid_deltas.groupby('fecha_str')['delta_sec'].agg(['mean', 'count']).reset_index()
    daily_evolution = [
        {
            "fecha": row['fecha_str'],
            "avg_minutes": round(row['mean'] / 60.0, 2),
            "avg_time_str": format_seconds(row['mean']),
            "count": int(row['count'])
        }
        for _, row in daily_grp.iterrows()
    ]

    # --- 2. Volumen por Hora del Día (0 a 23 hs) ---
    df['hora'] = df['Fecha_Inicio'].dt.hour
    hourly_grp = df.groupby('hora').size().reindex(range(24), fill_value=0)
    hourly_volume = [
        {"hora": f"{h:02d}:00", "count": int(cnt)}
        for h, cnt in hourly_grp.items()
    ]

    # --- 3. Rendimiento por Usuario (Tiempo Promedio Intra-Día por Técnico) ---
    user_performance = []
    if 'Usuario' in df.columns:
        user_grp = df_valid_deltas.groupby('Usuario')['delta_sec'].agg(['mean', 'count']).reset_index()
        user_performance = [
            {
                "usuario": str(row['Usuario']),
                "avg_minutes": round(row['mean'] / 60.0, 2),
                "avg_time_str": format_seconds(row['mean']),
                "count": int(row['count'])
            }
            for _, row in user_grp.iterrows()
        ]
        user_performance.sort(key=lambda x: x['avg_minutes'])

    return {
        "has_data": True,
        "total_items": len(df),
        "total_deltas": len(df_deltas),
        "avg_time_seconds": avg_sec,
        "avg_time_str": format_seconds(avg_sec),
        "median_time_str": format_seconds(median_sec),
        "min_time_str": format_seconds(min_sec),
        "max_time_str": format_seconds(max_sec),
        "daily_evolution": daily_evolution,
        "hourly_volume": hourly_volume,
        "user_performance": user_performance
    }

def generate_analytics_excel(analytics_data: dict, df_resumen: pd.DataFrame, df_detalle: pd.DataFrame, filters_info: dict = None) -> bytes:
    """
    Genera un libro de Excel (.xlsx) estructurado en 4 pestañas con formato visual profesional:
      - Hoja 1: Resumen y KPIs de Análisis
      - Hoja 2: Evolución Diaria de Tiempos
      - Hoja 3: Ritmo por Hora del Día
      - Hoja 4: Detalle Equipos Analizados
    """
    wb = openpyxl.Workbook()
    
    # Definición de Estilos de Formato
    header_fill = PatternFill(start_color="1E1B4B", end_color="1E1B4B", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    
    title_font = Font(name="Calibri", size=16, bold=True, color="1E1B4B")
    subtitle_font = Font(name="Calibri", size=11, bold=True, color="4B5563")
    
    kpi_fill = PatternFill(start_color="F3F4F6", end_color="F3F4F6", fill_type="solid")
    kpi_label_font = Font(name="Calibri", size=10, color="6B7280", bold=True)
    kpi_value_font = Font(name="Calibri", size=14, color="7C3AED", bold=True)
    
    thin_border = Border(
        left=Side(style='thin', color='E5E7EB'),
        right=Side(style='thin', color='E5E7EB'),
        top=Side(style='thin', color='E5E7EB'),
        bottom=Side(style='thin', color='E5E7EB')
    )

    # -------------------------------------------------------------
    # HOJA 1: Resumen y KPIs
    # -------------------------------------------------------------
    ws1 = wb.active
    ws1.title = "Resumen & KPIs"
    ws1.views.sheetView[0].showGridLines = True

    ws1["A1"] = "ANÁLISIS DE TIEMPOS Y RENDIMIENTO OPERATIVO CDR"
    ws1["A1"].font = title_font

    ws1["A2"] = "Informe de tiempos de procesamiento intra-día por usuario y por equipo"
    ws1["A2"].font = subtitle_font

    # Tabla de Filtros Aplicados
    ws1["A4"] = "Parámetro"
    ws1["B4"] = "Valor Aplicado"
    ws1["A4"].fill = header_fill
    ws1["B4"].fill = header_fill
    ws1["A4"].font = header_font
    ws1["B4"].font = header_font

    filters = filters_info or {}
    filter_rows = [
        ("Fecha Desde", filters.get("fecha_inicio", "N/A")),
        ("Fecha Hasta", filters.get("fecha_fin", "N/A")),
        ("Clientes Filtrados", ", ".join(map(str, filters.get("emp_ids", []))) if filters.get("emp_ids") else "Todos los clientes"),
        ("Artículo (Filtro)", str(filters.get("art_id")) if filters.get("art_id") else "Todos los artículos"),
        ("Usuario/s (Filtro)", filters.get("usuarios", "Todos")),
        ("Solo Procesados OK (ss_id = 2)", "SÍ" if filters.get("solo_procesados_ok") else "NO (Todos los estados)")
    ]

    for r_idx, (k, v) in enumerate(filter_rows, start=5):
        ws1.cell(row=r_idx, column=1, value=k).font = Font(name="Calibri", bold=True)
        ws1.cell(row=r_idx, column=2, value=v)
        ws1.cell(row=r_idx, column=1).border = thin_border
        ws1.cell(row=r_idx, column=2).border = thin_border

    # Indicadores KPI Clave
    ws1["D4"] = "Indicador Clave (KPI)"
    ws1["E4"] = "Resultado"
    ws1["D4"].fill = header_fill
    ws1["E4"].fill = header_fill
    ws1["D4"].font = header_font
    ws1["E4"].font = header_font

    kpis = [
        ("⏱️ Tiempo Promedio / Equipo (Intra-Día por Usuario)", analytics_data.get("avg_time_str", "N/A")),
        ("⚡ Mediana de Tiempo", analytics_data.get("median_time_str", "N/A")),
        ("🚀 Tiempo Mínimo de Procesamiento", analytics_data.get("min_time_str", "N/A")),
        ("🐢 Tiempo Máximo de Procesamiento", analytics_data.get("max_time_str", "N/A")),
        ("📊 Total Equipos Analizados", analytics_data.get("total_items", 0)),
        ("🔄 Total Pares de Intervalos Intra-Día", analytics_data.get("total_deltas", 0))
    ]

    for r_idx, (k, v) in enumerate(kpis, start=5):
        c1 = ws1.cell(row=r_idx, column=4, value=k)
        c2 = ws1.cell(row=r_idx, column=5, value=v)
        c1.font = kpi_label_font
        c2.font = kpi_value_font
        c1.fill = kpi_fill
        c2.fill = kpi_fill
        c1.border = thin_border
        c2.border = thin_border

    # -------------------------------------------------------------
    # HOJA 2: Evolución Diaria
    # -------------------------------------------------------------
    ws2 = wb.create_sheet(title="Evolución Diaria")
    ws2.views.sheetView[0].showGridLines = True
    
    headers_evo = ["Fecha", "Tiempo Promedio (Minutos)", "Tiempo Promedio Formateado", "Equipos Procesados"]
    for c_idx, h in enumerate(headers_evo, start=1):
        cell = ws2.cell(row=1, column=c_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font

    evo_data = analytics_data.get("daily_evolution", [])
    for r_idx, d in enumerate(evo_data, start=2):
        ws2.cell(row=r_idx, column=1, value=d["fecha"])
        ws2.cell(row=r_idx, column=2, value=d["avg_minutes"])
        ws2.cell(row=r_idx, column=3, value=d["avg_time_str"])
        ws2.cell(row=r_idx, column=4, value=d["count"])
        for c in range(1, 5):
            ws2.cell(row=r_idx, column=c).border = thin_border

    # -------------------------------------------------------------
    # HOJA 3: Ritmo por Hora del Día
    # -------------------------------------------------------------
    ws3 = wb.create_sheet(title="Ritmo por Hora")
    ws3.views.sheetView[0].showGridLines = True

    headers_vol = ["Hora del Día", "Cantidad de Equipos Procesados"]
    for c_idx, h in enumerate(headers_vol, start=1):
        cell = ws3.cell(row=1, column=c_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font

    vol_data = analytics_data.get("hourly_volume", [])
    for r_idx, v in enumerate(vol_data, start=2):
        ws3.cell(row=r_idx, column=1, value=v["hora"])
        ws3.cell(row=r_idx, column=2, value=v["count"])
        for c in range(1, 3):
            ws3.cell(row=r_idx, column=c).border = thin_border

    # -------------------------------------------------------------
    # HOJA 4: Rendimiento por Usuario
    # -------------------------------------------------------------
    ws4 = wb.create_sheet(title="Rendimiento por Usuario")
    ws4.views.sheetView[0].showGridLines = True

    headers_usr = ["Usuario / Técnico", "Tiempo Promedio (Minutos)", "Tiempo Promedio Formateado", "Equipos Procesados"]
    for c_idx, h in enumerate(headers_usr, start=1):
        cell = ws4.cell(row=1, column=c_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font

    usr_data = analytics_data.get("user_performance", [])
    for r_idx, u in enumerate(usr_data, start=2):
        ws4.cell(row=r_idx, column=1, value=u["usuario"])
        ws4.cell(row=r_idx, column=2, value=u["avg_minutes"])
        ws4.cell(row=r_idx, column=3, value=u["avg_time_str"])
        ws4.cell(row=r_idx, column=4, value=u["count"])
        for c in range(1, 5):
            ws4.cell(row=r_idx, column=c).border = thin_border

    # -------------------------------------------------------------
    # HOJA 5: Detalle de Equipos Analizados (df_detalle)
    # -------------------------------------------------------------
    if df_detalle is not None and not df_detalle.empty:
        ws5 = wb.create_sheet(title="Detalle Equipos Analizados")
        ws5.views.sheetView[0].showGridLines = True

        cols = list(df_detalle.columns)
        for c_idx, col_name in enumerate(cols, start=1):
            cell = ws5.cell(row=1, column=c_idx, value=str(col_name))
            cell.fill = header_fill
            cell.font = header_font

        for r_idx, row in enumerate(df_detalle.to_dict(orient='records'), start=2):
            for c_idx, col_name in enumerate(cols, start=1):
                val = row[col_name]
                ws5.cell(row=r_idx, column=c_idx, value=str(val) if val is not None else "")
                ws5.cell(row=r_idx, column=c_idx).border = thin_border

    # Autoajuste de anchos de columnas para todas las hojas
    for sheet in wb.worksheets:
        for col in sheet.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                val_str = str(cell.value or '')
                if len(val_str) > max_len:
                    max_len = len(val_str)
            sheet.column_dimensions[col_letter].width = max(max_len + 4, 12)

    # Guardar en buffer BytesIO
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output.getvalue()
