#!/bin/bash
# ==============================================================================
# Script de Desinstalación del Servicio Systemd para Análisis de Datos CDR
# ==============================================================================

set -e

SERVICE_NAME="analisis_data_cdr"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

echo -e "\033[0;33m🗑️  Desinstalando servicio systemd: ${SERVICE_NAME}...\033[0m"

if [ "$EUID" -ne 0 ]; then
    echo -e "🔑 Se requieren permisos de superusuario (sudo) para remover ${SERVICE_FILE}..."
    sudo systemctl stop "${SERVICE_NAME}.service" || true
    sudo systemctl disable "${SERVICE_NAME}.service" || true
    sudo rm -f "$SERVICE_FILE"
    sudo systemctl daemon-reload
    sudo systemctl reset-failed
else
    systemctl stop "${SERVICE_NAME}.service" || true
    systemctl disable "${SERVICE_NAME}.service" || true
    rm -f "$SERVICE_FILE"
    systemctl daemon-reload
    systemctl reset-failed
fi

echo -e "\033[0;32m✅ Servicio ${SERVICE_NAME} detenido y desinstalado correctamente.\033[0m"
