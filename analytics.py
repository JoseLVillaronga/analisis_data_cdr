import pandas as pd
import numpy as np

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
    Calcula el tiempo promedio entre equipos procesados de forma continua (Opción A: Intra-Día).
    
    Regla de la Opción A:
      - Se calculan únicamente los deltas entre registros consecutivos DENTRO DEL MISMO DÍA HÁBIL.
      - Se omiten los deltas que conectan el último registro de un día con el primero del día siguiente.
      - Elimina por completo interferencias por noches, fines de semana y feriados.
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

    timestamps = df['Fecha_Inicio']
    
    # Mapear deltas intra-día
    deltas_list = []
    
    # Marcador para indicar en df si una fila tiene delta válido con su anterior
    delta_col_values = [np.nan] * len(df)

    for i in range(1, len(timestamps)):
        t_prev = timestamps[i - 1]
        t_curr = timestamps[i]

        # Opción A: Solo considerar si ocurren exactamente dentro del mismo día calendario y es día de semana (Lunes a Viernes)
        if t_prev.date() == t_curr.date() and t_curr.weekday() < 5:
            sec = (t_curr - t_prev).total_seconds()
            if sec >= 0:
                deltas_list.append(sec)
                delta_col_values[i] = sec

    df['delta_sec'] = delta_col_values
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

    # Métricas globales intra-día
    avg_sec = float(df_deltas.mean())
    median_sec = float(df_deltas.median())
    min_sec = float(df_deltas.min())
    max_sec = float(df_deltas.max())

    # --- 1. Evolución Diaria (Tiempo Promedio Intra-Día en minutos) ---
    df['fecha_str'] = df['Fecha_Inicio'].dt.strftime('%Y-%m-%d')
    df['weekday'] = df['Fecha_Inicio'].dt.weekday
    
    # Filtrar filas que tienen delta intra-día válido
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

    # --- 3. Rendimiento por Usuario (Tiempo Promedio Intra-Día) ---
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
