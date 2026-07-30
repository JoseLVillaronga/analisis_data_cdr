from queries import build_reparaciones_query, QUERY_GET_EMPRESAS, QUERY_GET_ARTICULOS
from db import run_query

def test_query_builder():
    print("--- 1. Probando construcción dinámica de consultas SQL ---")

    # Caso 1: Sin filtros de cliente ni artículo (solo fechas)
    sql1, params1 = build_reparaciones_query('2026-05-20', '2026-07-30')
    print("Caso 1 (Sin clientes/artículos):")
    print("SQL:", sql1)
    print("Params:", params1)
    assert "art_id = :art_id" not in sql1, "No debería incluir art_id = :art_id"
    assert "emp_id IN" not in sql1, "No debería incluir emp_id IN"

    # Caso 2: Con filtro de 2 clientes y 1 artículo
    sql2, params2 = build_reparaciones_query('2026-05-20', '2026-07-30', emp_ids=[121, 150], art_id=777)
    print("\nCaso 2 (Clientes [121, 150] y Artículo 777):")
    print("SQL:", sql2)
    print("Params:", params2)
    assert "emp_id IN (:emp_id_0, :emp_id_1)" in sql2, "Debería incluir emp_id IN con placeholders"
    assert "art_id = :art_id" in sql2, "Debería incluir art_id = :art_id"
    assert params2["emp_id_0"] == 121
    assert params2["emp_id_1"] == 150
    assert params2["art_id"] == 777

    print("✅ Pruebas del generador SQL completadas con éxito.\n")

def test_catalogs():
    print("--- 2. Probando obtención de catálogos desde MySQL ---")
    try:
        df_emp = run_query(QUERY_GET_EMPRESAS)
        print(f"✅ Catálogo de Empresas cargado ({len(df_emp)} clientes encontrados).")
        if not df_emp.empty:
            print("Primeros 3 clientes:", df_emp.head(3).to_dict(orient='records'))

        df_art = run_query(QUERY_GET_ARTICULOS)
        print(f"✅ Catálogo de Artículos cargado ({len(df_art)} artículos encontrados).")
        if not df_art.empty:
            print("Primeros 3 artículos:", df_art.head(3).to_dict(orient='records'))

    except Exception as e:
        print(f"❌ Error al consultar catálogos: {e}")

if __name__ == '__main__':
    test_query_builder()
    test_catalogs()
