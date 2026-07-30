#!/bin/bash
# ==============================================================================
# Script de Instalación del Servicio Systemd para Análisis de Datos CDR
# ==============================================================================

set -e

SERVICE_NAME="analisis_data_cdr"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

# Obtener directorio del proyecto y usuario actual
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CURRENT_USER="$(whoami)"
CURRENT_GROUP="$(id -g -n)"

# Verificar que exista el entorno virtual venv
VENV_PYTHON="${PROJECT_DIR}/venv/bin/python"
VENV_GUNICORN="${PROJECT_DIR}/venv/bin/gunicorn"

if [ ! -f "$VENV_GUNICORN" ]; then
    echo -e "\033[0;31m❌ Error: No se encontró Gunicorn en ${VENV_GUNICORN}.\033[0m"
    echo -e "Por favor ejecuta primero: python -m venv venv && ./venv/bin/pip install -r requirements.txt"
    exit 1
fi

echo -e "\033[0;34m⚙️  Instalando servicio systemd: ${SERVICE_NAME}...\033[0m"
echo -e "📂 Directorio del Proyecto: ${PROJECT_DIR}"
echo -e "👤 Usuario: ${CURRENT_USER}:${CURRENT_GROUP}"

# Generar archivo de servicio systemd temporal
TEMP_SERVICE="$(mktemp)"

cat <<EOF > "$TEMP_SERVICE"
[Unit]
Description=Servicio de Análisis de Datos CDR (Gunicorn Web App)
After=network.target mysql.service mariadb.service
Wants=mysql.service

[Service]
Type=notify
User=${CURRENT_USER}
Group=${CURRENT_GROUP}
WorkingDirectory=${PROJECT_DIR}
Environment="PATH=${PROJECT_DIR}/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
ExecStart=${VENV_GUNICORN} --workers 1 --threads 4 --bind 0.0.0.0:8500 app:app
ExecReload=/bin/kill -s HUP \$MAINPID
KillMode=mixed
TimeoutStopSec=5
PrivateTmp=true
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

# Copiar servicio a /etc/systemd/system/ requiriendo sudo si no es root
if [ "$EUID" -ne 0 ]; then
    echo -e "\033[0;33m🔑 Se requieren permisos de superusuario (sudo) para copiar el servicio a ${SERVICE_FILE}...\033[0m"
    sudo cp "$TEMP_SERVICE" "$SERVICE_FILE"
    sudo chmod 644 "$SERVICE_FILE"
    sudo systemctl daemon-reload
    sudo systemctl enable "${SERVICE_NAME}.service"
    sudo systemctl restart "${SERVICE_NAME}.service"
else
    cp "$TEMP_SERVICE" "$SERVICE_FILE"
    chmod 644 "$SERVICE_FILE"
    systemctl daemon-reload
    systemctl enable "${SERVICE_NAME}.service"
    systemctl restart "${SERVICE_NAME}.service"
fi

rm -f "$TEMP_SERVICE"

echo -e "\033[0;32m✅ Servicio ${SERVICE_NAME} instalado y activado correctamente.\033[0m"
echo -e "\033[0;36m---------------------------------------------------------\033[0m"
echo -e " Comandos útiles para administrar el servicio:"
echo -e "  • Estado del servicio:   sudo systemctl status ${SERVICE_NAME}"
echo -e "  • Reiniciar servicio:    sudo systemctl restart ${SERVICE_NAME}"
echo -e "  • Detener servicio:      sudo systemctl stop ${SERVICE_NAME}"
echo -e "  • Ver logs en vivo:      sudo journalctl -u ${SERVICE_NAME} -f"
echo -e "\033[0;36m---------------------------------------------------------\033[0m"
