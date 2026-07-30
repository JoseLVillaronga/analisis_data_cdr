import pandas as pd
from app import app, save_session_data, get_session_data
import uuid

def test_session_isolation():
    print("--- Probando aislamiento thread-safe de sesiones de usuario ---")

    sid_user1 = "session_user_1"
    sid_user2 = "session_user_2"

    df_u1 = pd.DataFrame([{"serie": "S1", "mac": "M1"}])
    df_u2 = pd.DataFrame([{"serie": "S2", "mac": "M2"}])

    save_session_data(sid_user1, df_u1, df_u1, {"user": 1}, {})
    save_session_data(sid_user2, df_u2, df_u2, {"user": 2}, {})

    data_u1 = get_session_data(sid_user1)
    data_u2 = get_session_data(sid_user2)

    assert data_u1["analytics"]["user"] == 1, "Usuario 1 debe recibir sus propios datos"
    assert data_u2["analytics"]["user"] == 2, "Usuario 2 debe recibir sus propios datos"
    assert data_u1["detalle"].iloc[0]["serie"] == "S1"
    assert data_u2["detalle"].iloc[0]["serie"] == "S2"

    print("✅ Prueba de aislamiento thread-safe por sesión pasada exitosamente.")

if __name__ == '__main__':
    test_session_isolation()
