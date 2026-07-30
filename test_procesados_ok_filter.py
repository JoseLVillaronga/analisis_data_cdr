from queries import build_detalle_reparaciones_query
from db import run_query

def test_procesados_ok():
    print("--- Probando filtro Solo Procesados OK (ss_id = 2) en Dataset 2 ---")

    fecha_ini = '2026-05-20'
    fecha_fin = '2026-07-30'
    emp_ids = [121, 93]
    usuarios = ['ycabrera']

    # Test 1: solo_procesados_ok = False
    sql1, params1 = build_detalle_reparaciones_query(fecha_ini, fecha_fin, emp_ids=emp_ids, usuarios=usuarios, solo_procesados_ok=False)
    print("\nCaso 1 (solo_procesados_ok = False):")
    print("SQL:", sql1)
    assert "AND ls.ss_id = :ss_id" not in sql1, "No debería incluir ss_id = :ss_id"
    df1 = run_query(sql1, params=params1)
    print(f"📊 Filas obtenidas sin filtro de ss_id: {len(df1)}")

    # Test 2: solo_procesados_ok = True
    sql2, params2 = build_detalle_reparaciones_query(fecha_ini, fecha_fin, emp_ids=emp_ids, usuarios=usuarios, solo_procesados_ok=True)
    print("\nCaso 2 (solo_procesados_ok = True):")
    print("SQL:", sql2)
    print("Params:", params2)
    assert "AND ls.ss_id = :ss_id" in sql2, "Debería incluir AND ls.ss_id = :ss_id"
    assert params2["ss_id"] == 2
    df2 = run_query(sql2, params=params2)
    print(f"📊 Filas obtenidas con ss_id = 2: {len(df2)}")

    if not df2.empty:
        print("\nPrimeros registros (ss_id = 2):")
        print(df2[['serie', 'mac', 'Cliente', 'Usuario', 'ss_id']].head(3).to_string(index=False))

    print("\n✅ Prueba de filtro solo_procesados_ok finalizada con éxito.")

if __name__ == '__main__':
    test_procesados_ok()
