import time
from queries import build_detalle_reparaciones_query
from db import run_query

def test_lote_stock_join():
    print("--- Probando consulta del Dataset 2 con INNER JOIN lote_stock ---")

    fecha_ini = '2026-05-20'
    fecha_fin = '2026-07-30'
    emp_ids = [121, 93]
    art_id = None
    usuarios = ['ycabrera']

    sql, params = build_detalle_reparaciones_query(fecha_ini, fecha_fin, emp_ids=emp_ids, art_id=art_id, usuarios=usuarios)
    print("\nDataset 2 SQL Generada:")
    print("SQL:", sql)
    print("Params:", params)

    assert "INNER JOIN lote_stock AS ls" in sql, "Debería incluir INNER JOIN lote_stock AS ls"
    assert "rep.lstk_id = ls.lstk_id" in sql, "Debería incluir rep.lstk_id = ls.lstk_id"

    start_time = time.time()
    df = run_query(sql, params=params)
    elapsed = time.time() - start_time

    print(f"\n⚡ Consulta completada en {elapsed:.4f} segundos.")
    print(f"📊 Filas obtenidas: {len(df)}")
    print(f"📋 Columnas: {list(df.columns)}")
    if not df.empty:
        print("\nPrimeros 3 registros:")
        print(df.head(3).to_string(index=False))

    print("\n✅ Prueba de unión con lote_stock finalizada con éxito.")

if __name__ == '__main__':
    test_lote_stock_join()
