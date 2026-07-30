from queries import build_detalle_reparaciones_query
from db import run_query

def test_usuario_filter():
    print("--- Probando filtro de Usuario/s en Dataset 2 ---")

    fecha_ini = '2026-05-20'
    fecha_fin = '2026-07-30'
    emp_ids = [121, 93]
    art_id = None
    usuarios = ['ycabrera']

    sql, params = build_detalle_reparaciones_query(fecha_ini, fecha_fin, emp_ids=emp_ids, art_id=art_id, usuarios=usuarios)
    print("\nDataset 2 SQL Generada:")
    print("SQL:", sql)
    print("Params:", params)

    assert "AND rep.cli_usuario IN (:user_0)" in sql, "La consulta debe incluir cli_usuario IN"
    assert params["user_0"] == "ycabrera"

    df = run_query(sql, params=params)
    print(f"\n✅ Filas obtenidas para usuario(s) {usuarios}: {len(df)}")
    if not df.empty:
        print(df[['serie', 'mac', 'Cliente', 'Usuario']].head(3).to_string(index=False))

    print("\n✅ Prueba de filtro de usuarios finalizada con éxito.")

if __name__ == '__main__':
    test_usuario_filter()
