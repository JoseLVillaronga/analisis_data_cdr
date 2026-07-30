from queries import validate_date_range, QUERY_REPARACIONES_POR_CLIENTE_Y_ARTICULO
from db import run_query, test_connection

def test_validation():
    print("--- 1. Probando validación de rango de fechas ---")
    
    # Test 1: Válido (1 mes)
    val1, res1_1, res1_2 = validate_date_range('2026-05-20', '2026-06-20')
    print(f"Rango 1 mes (2026-05-20 a 2026-06-20): Válido? {val1}")
    assert val1 == True, "Debería ser válido"
    
    # Test 2: Inválido (> 2 meses / 70 días)
    val2, msg2 = validate_date_range('2026-01-01', '2026-04-01')
    print(f"Rango 3 meses (2026-01-01 a 2026-04-01): Válido? {val2} | Mensaje: '{msg2}'")
    assert val2 == False, "Debería ser rechazado por ser mayor a 2 meses"
    
    # Test 3: Fecha fin menor a fecha inicio
    val3, msg3 = validate_date_range('2026-06-01', '2026-05-01')
    print(f"Rango invertido (2026-06-01 a 2026-05-01): Válido? {val3} | Mensaje: '{msg3}'")
    assert val3 == False, "Debería ser rechazado por fecha fin < fecha inicio"
    
    print("✅ Todas las pruebas de validaciones pasaron exitosamente.\n")

def test_database_query():
    print("--- 2. Probando la consulta SQL en la base de datos MySQL ---")
    conn_res = test_connection()
    if not conn_res['success']:
        print(f"❌ Error al conectar a la BD: {conn_res['error']}")
        return

    params = {
        "fecha_inicio": "2026-05-20",
        "fecha_fin": "2026-07-30"
    }
    print(f"Ejecutando consulta con parámetros: {params}")
    try:
        df = run_query(QUERY_REPARACIONES_POR_CLIENTE_Y_ARTICULO, params=params)
        print(f"✅ Consulta ejecutada correctamente.")
        print(f"📊 Filas obtenidas: {len(df)}")
        print(f"📋 Columnas: {list(df.columns)}")
        if not df.empty:
            print("\nPrimeros 5 registros:")
            print(df.head(5).to_string(index=False))
        else:
            print("El dataset no retornó registros para las fechas especificadas (esto es normal si la BD está limpia o sin registros en ese rango).")
    except Exception as e:
        print(f"❌ Error al ejecutar la consulta SQL: {e}")

if __name__ == '__main__':
    test_validation()
    test_database_query()
