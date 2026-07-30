from datetime import datetime

QUERY_GET_EMPRESAS = "SELECT emp_id, emp_razon_social FROM empresas ORDER BY emp_razon_social;"
QUERY_GET_ARTICULOS = "SELECT art_id, articulo FROM articulos_vista ORDER BY articulo;"

MAX_DIAS_RANGO = 62  # 2 meses aproximados

def validate_date_range(fecha_inicio_str: str, fecha_fin_str: str):
    """Valida formato de fechas YYYY-MM-DD y rango máximo de 2 meses."""
    try:
        inicio = datetime.strptime(fecha_inicio_str, '%Y-%m-%d').date()
        fin = datetime.strptime(fecha_fin_str, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return False, "Las fechas deben tener el formato válido YYYY-MM-DD."

    if fin < inicio:
        return False, "La fecha de fin no puede ser anterior a la fecha de inicio."

    diferencia_dias = (fin - inicio).days
    if diferencia_dias > MAX_DIAS_RANGO:
        return False, f"El rango seleccionado ({diferencia_dias} días) excede el máximo permitido de 2 meses ({MAX_DIAS_RANGO} días)."

    return True, inicio, fin

def _build_where_clause(fecha_inicio_str: str, fecha_fin_str: str, emp_ids: list = None, art_id=None):
    """Helper interno para construir la cláusula WHERE sargable y segura para el Dataset 1."""
    where_conditions = ["rep_fecha_inicio BETWEEN :fecha_inicio AND :fecha_fin"]
    params = {
        "fecha_inicio": f"{fecha_inicio_str} 00:00:00",
        "fecha_fin": f"{fecha_fin_str} 23:59:59"
    }

    if emp_ids and isinstance(emp_ids, list) and len(emp_ids) > 0:
        placeholders = []
        for idx, eid in enumerate(emp_ids):
            param_key = f"emp_id_{idx}"
            placeholders.append(f":{param_key}")
            params[param_key] = int(eid)
        where_conditions.append(f"emp_id IN ({', '.join(placeholders)})")

    if art_id is not None and str(art_id).strip() != '':
        where_conditions.append("art_id = :art_id")
        params["art_id"] = int(art_id)

    return " AND ".join(where_conditions), params

def build_reparaciones_query(fecha_inicio_str: str, fecha_fin_str: str, emp_ids: list = None, art_id=None):
    """Construye la consulta del Dataset 1 (Resumen agrupado por Cliente y Artículo)."""
    where_clause, params = _build_where_clause(fecha_inicio_str, fecha_fin_str, emp_ids, art_id)

    sql = f"""SELECT rep.emp_id,emp_razon_social AS Cliente,rep.art_id,articulo AS Articulo,SUM(rep.cantidad) AS Cantidad
FROM (SELECT emp_id,art_id,COUNT(rep_id) AS cantidad FROM reparacion WHERE {where_clause} GROUP BY emp_id,art_id) AS rep INNER JOIN empresas AS e INNER JOIN articulos_vista AS a
ON rep.emp_id = e.emp_id AND rep.art_id = a.art_id
GROUP BY emp_razon_social,articulo ORDER BY emp_razon_social,articulo;"""

    return sql, params

def build_detalle_reparaciones_query(fecha_inicio_str: str, fecha_fin_str: str, emp_ids: list = None, art_id=None, usuarios: list = None, solo_procesados_ok: bool = False):
    """
    Construye la consulta del Dataset 2 (Detalle de equipos: serie, mac, cliente, emp_id, articulo, art_id, rep_fecha_inicio, cli_usuario, lstk_id, ss_id)
    uniendo con lote_stock AS ls y aplicando los filtros de emp_id, art_id, cli_usuario y ss_id = 2 en las cláusulas ON.
    """
    params = {
        "fecha_inicio": f"{fecha_inicio_str} 00:00:00",
        "fecha_fin": f"{fecha_fin_str} 23:59:59"
    }

    emp_condition = ""
    if emp_ids and isinstance(emp_ids, list) and len(emp_ids) > 0:
        placeholders = []
        for idx, eid in enumerate(emp_ids):
            param_key = f"emp_id_{idx}"
            placeholders.append(f":{param_key}")
            params[param_key] = int(eid)
        emp_condition = f" AND rep.emp_id IN ({', '.join(placeholders)})"

    art_condition = ""
    if art_id is not None and str(art_id).strip() != '':
        art_condition = " AND rep.art_id = :art_id"
        params["art_id"] = int(art_id)

    user_condition = ""
    if usuarios and isinstance(usuarios, list) and len(usuarios) > 0:
        placeholders = []
        for idx, u in enumerate(usuarios):
            param_key = f"user_{idx}"
            placeholders.append(f":{param_key}")
            params[param_key] = str(u).strip()
        user_condition = f" AND rep.cli_usuario IN ({', '.join(placeholders)})"

    ssid_condition = ""
    if solo_procesados_ok:
        ssid_condition = " AND ls.ss_id = :ss_id"
        params["ss_id"] = 2

    sql = f"""SELECT rep_serie AS serie,rep_mac AS mac,emp_razon_social AS Cliente,rep.emp_id,articulo AS Articulo,rep.art_id,rep_fecha_inicio AS Fecha_Inicio,rep.cli_usuario AS Usuario,rep.lstk_id,ls.ss_id 
FROM (SELECT * FROM reparacion WHERE rep_fecha_inicio BETWEEN :fecha_inicio AND :fecha_fin) AS rep INNER JOIN empresas AS e INNER JOIN articulos_vista AS a INNER JOIN lote_stock AS ls
ON rep.emp_id = e.emp_id AND rep.art_id = a.art_id AND rep.lstk_id = ls.lstk_id{emp_condition}{art_condition}{user_condition}{ssid_condition};"""

    return sql, params
