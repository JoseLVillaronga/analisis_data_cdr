import os
import io
import uuid
import threading
import pandas as pd
from flask import Flask, render_template, jsonify, request, send_file, session
from config import Config
from db import test_connection, run_query
from queries import (
    QUERY_GET_EMPRESAS,
    QUERY_GET_ARTICULOS,
    validate_date_range,
    build_reparaciones_query,
    build_detalle_reparaciones_query
)
from analytics import calculate_time_analytics, generate_analytics_excel

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = os.getenv("SECRET_KEY", "cdr_analytics_secure_key_2026_prod")

# Almacenamiento thread-safe seguro por sesión de usuario (máximo 50 sesiones activas en memoria)
_session_lock = threading.Lock()
active_user_sessions = {}
MAX_CACHED_SESSIONS = 50

def get_current_session_id():
    """Obtiene o crea una ID de sesión única por usuario/navegador."""
    if 'sid' not in session:
        session['sid'] = uuid.uuid4().hex
    return session['sid']

def save_session_data(sid: str, resumen_df: pd.DataFrame, detalle_df: pd.DataFrame, analytics_data: dict, filters_info: dict):
    """Guarda los datasets y analíticas de forma thread-safe limitando la memoria."""
    with _session_lock:
        if len(active_user_sessions) >= MAX_CACHED_SESSIONS:
            # Eliminar la sesión más antigua si superamos el límite
            oldest_sid = next(iter(active_user_sessions))
            active_user_sessions.pop(oldest_sid, None)
            
        active_user_sessions[sid] = {
            "resumen": resumen_df,
            "detalle": detalle_df,
            "analytics": analytics_data,
            "filters": filters_info
        }

def get_session_data(sid: str) -> dict:
    """Obtiene los datasets asociados a la sesión del usuario de forma thread-safe."""
    with _session_lock:
        return active_user_sessions.get(sid, {})

@app.route('/')
def index():
    get_current_session_id() # Inicializar cookie de sesión
    return render_template(
        'index.html',
        db_name=Config.DB_DATABASE,
        db_host=Config.DB_HOST,
        app_port=Config.APP_PORT
    )

@app.route('/api/health')
def health_check():
    """Retorna el estado de la conexión a la base de datos MySQL."""
    res = test_connection()
    return jsonify(res)

@app.route('/api/empresas')
def get_empresas():
    """Retorna el catálogo de empresas/clientes."""
    try:
        df = run_query(QUERY_GET_EMPRESAS)
        return jsonify({"success": True, "empresas": df.to_dict(orient='records')})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/articulos')
def get_articulos():
    """Retorna el catálogo de artículos para el buscador autocompletado."""
    try:
        df = run_query(QUERY_GET_ARTICULOS)
        return jsonify({"success": True, "articulos": df.to_dict(orient='records')})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/query/reparaciones', methods=['POST'])
def get_reparaciones_datasets():
    """Ejecuta ambas consultas y calcula el análisis estadístico de tiempos."""
    sid = get_current_session_id()
    data = request.get_json() or {}
    fecha_inicio_str = data.get('fecha_inicio', '')
    fecha_fin_str = data.get('fecha_fin', '')
    emp_ids = data.get('emp_ids', [])
    art_id = data.get('art_id', None)
    solo_procesados_ok = bool(data.get('solo_procesados_ok', False))
    
    # Horas de jornada laboral activa (por defecto 08:00 a 18:00 hs)
    work_start_hour = int(data.get('work_start_hour', 8))
    work_end_hour = int(data.get('work_end_hour', 18))

    # Procesar campo de texto de usuarios (separados por comas)
    usuarios_raw = data.get('usuarios', '')
    if isinstance(usuarios_raw, str):
        usuarios = [u.strip() for u in usuarios_raw.split(',') if u.strip()]
    elif isinstance(usuarios_raw, list):
        usuarios = [str(u).strip() for u in usuarios_raw if str(u).strip()]
    else:
        usuarios = []

    # Validar rango de fechas (no mayor a 2 meses / 62 días)
    validation_result = validate_date_range(fecha_inicio_str, fecha_fin_str)
    if not validation_result[0]:
        return jsonify({"success": False, "error": validation_result[1]}), 400

    try:
        filters_info = {
            "fecha_inicio": fecha_inicio_str,
            "fecha_fin": fecha_fin_str,
            "emp_ids": emp_ids,
            "art_id": art_id,
            "usuarios": usuarios_raw,
            "solo_procesados_ok": solo_procesados_ok
        }

        # 1. Dataset 1: Resumen agrupado
        sql_resumen, params_resumen = build_reparaciones_query(
            fecha_inicio_str=fecha_inicio_str,
            fecha_fin_str=fecha_fin_str,
            emp_ids=emp_ids,
            art_id=art_id
        )
        df_resumen = run_query(sql_resumen, params=params_resumen)

        # 2. Dataset 2: Detalle de equipos (serie, mac, cliente, emp_id, articulo, art_id, fecha_inicio, usuario, lstk_id, ss_id)
        sql_detalle, params_detalle = build_detalle_reparaciones_query(
            fecha_inicio_str=fecha_inicio_str,
            fecha_fin_str=fecha_fin_str,
            emp_ids=emp_ids,
            art_id=art_id,
            usuarios=usuarios,
            solo_procesados_ok=solo_procesados_ok
        )
        df_detalle = run_query(sql_detalle, params=params_detalle)

        # 3. Análisis estadístico de tiempos de procesamiento (Opción A: Intra-Día)
        analytics_result = calculate_time_analytics(
            df_detalle,
            work_start_hour=work_start_hour,
            work_end_hour=work_end_hour
        )

        # Guardar en almacenamiento de sesión thread-safe
        save_session_data(sid, df_resumen, df_detalle, analytics_result, filters_info)

        # Métricas calculadas
        total_clientes = int(df_resumen['Cliente'].nunique()) if not df_resumen.empty and 'Cliente' in df_resumen.columns else 0
        total_articulos = int(df_resumen['Articulo'].nunique()) if not df_resumen.empty and 'Articulo' in df_resumen.columns else 0
        total_reparaciones = int(df_resumen['Cantidad'].sum()) if not df_resumen.empty and 'Cantidad' in df_resumen.columns else 0
        
        total_equipos_detalle = len(df_detalle)
        series_unicas = int(df_detalle['serie'].nunique()) if not df_detalle.empty and 'serie' in df_detalle.columns else 0
        macs_unicas = int(df_detalle['mac'].nunique()) if not df_detalle.empty and 'mac' in df_detalle.columns else 0

        # Previsualizaciones (primeros 500 registros)
        preview_resumen = df_resumen.head(500)
        preview_detalle = df_detalle.head(500)

        # Formatear SQL para visualización
        query_resumen_display = sql_resumen
        for k, v in params_resumen.items():
            query_resumen_display = query_resumen_display.replace(f":{k}", f"'{v}'" if isinstance(v, str) else str(v))

        query_detalle_display = sql_detalle
        for k, v in params_detalle.items():
            query_detalle_display = query_detalle_display.replace(f":{k}", f"'{v}'" if isinstance(v, str) else str(v))

        return jsonify({
            "success": True,
            "metrics": {
                "total_clientes": total_clientes,
                "total_articulos": total_articulos,
                "total_reparaciones": total_reparaciones,
                "total_equipos_detalle": total_equipos_detalle,
                "series_unicas": series_unicas,
                "macs_unicas": macs_unicas
            },
            "analytics": analytics_result,
            "resumen": {
                "row_count": len(df_resumen),
                "columns": list(df_resumen.columns),
                "data": preview_resumen.to_dict(orient='records'),
                "query_used": query_resumen_display
            },
            "detalle": {
                "row_count": len(df_detalle),
                "columns": list(df_detalle.columns),
                "data": preview_detalle.to_dict(orient='records'),
                "query_used": query_detalle_display
            }
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/export/analytics')
@app.route('/api/export/excel')
def export_analytics_excel_route():
    """Exporta el análisis completo de tiempos y datasets a un libro de Excel (.xlsx) estructurado."""
    sid = get_current_session_id()
    sess_data = get_session_data(sid)
    analytics_data = sess_data.get("analytics")
    
    if not analytics_data or not analytics_data.get("has_data"):
        return "No hay datos de análisis activos para exportar a Excel", 400

    try:
        excel_bytes = generate_analytics_excel(
            analytics_data=analytics_data,
            df_resumen=sess_data.get("resumen", pd.DataFrame()),
            df_detalle=sess_data.get("detalle", pd.DataFrame()),
            filters_info=sess_data.get("filters", {})
        )

        return send_file(
            io.BytesIO(excel_bytes),
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='analisis_tiempos_cdr.xlsx'
        )
    except Exception as e:
        return f"Error al generar Excel: {str(e)}", 500

@app.route('/api/export/resumen')
@app.route('/api/export')
def export_resumen():
    """Exporta el Dataset 1 (Resumen agrupado) a CSV."""
    sid = get_current_session_id()
    sess_data = get_session_data(sid)
    resumen_df = sess_data.get("resumen", pd.DataFrame())

    if resumen_df.empty:
        return "No hay dataset de resumen activo para exportar", 400

    output = io.BytesIO()
    resumen_df.to_csv(output, index=False, encoding='utf-8-sig')
    output.seek(0)

    return send_file(
        output,
        mimetype='text/csv',
        as_attachment=True,
        download_name='dataset_resumen_reparaciones.csv'
    )

@app.route('/api/export/detalle')
def export_detalle():
    """Exporta el Dataset 2 (Detalle de equipos: serie/mac/usuario) a CSV."""
    sid = get_current_session_id()
    sess_data = get_session_data(sid)
    detalle_df = sess_data.get("detalle", pd.DataFrame())

    if detalle_df.empty:
        return "No hay dataset de detalle activo para exportar", 400

    output = io.BytesIO()
    detalle_df.to_csv(output, index=False, encoding='utf-8-sig')
    output.seek(0)

    return send_file(
        output,
        mimetype='text/csv',
        as_attachment=True,
        download_name='dataset_detalle_equipos_reparaciones.csv'
    )

if __name__ == '__main__':
    print(f"🚀 Iniciando servidor de Análisis CDR en http://0.0.0.0:{Config.APP_PORT}")
    app.run(host='0.0.0.0', port=Config.APP_PORT, debug=False)
