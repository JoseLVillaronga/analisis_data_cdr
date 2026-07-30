# 📊 Sistema de Análisis de Datos CDR y Tiempos de Procesamiento

Sistema web de alto rendimiento construido con **Python (Flask)**, **MySQL** y **Pandas** para el análisis dinámico, auditoría y evaluación de tiempos de procesamiento de equipos CDR (*Call Detail Record / Reparaciones*).

---

## 🌟 Características Principales

### 1. Consultas y Datasets Temporales Múltiples
* **Dataset 1 (Resumen Agrupado por Cliente y Artículo)**: Visualización consolidada del volumen de reparaciones por cliente y tipo de artículo.
* **Dataset 2 (Detalle por Equipo)**: Análisis granular registro a registro incluyendo `serie`, `mac`, `Cliente`, `emp_id`, `Articulo`, `art_id`, `Fecha_Inicio`, `Usuario` (`cli_usuario`), `lstk_id` y estado del equipo (`ss_id`).

### 2. Optimizaciones de Rendimiento MySQL (Sargabilidad)
* **Aprovechamiento Estricto de Índices**: Eliminación de funciones `DATE()` en cláusulas de filtrado temporal (`rep_fecha_inicio BETWEEN 'YYYY-MM-DD 00:00:00' AND 'YYYY-MM-DD 23:59:59'`).
* **Empujado de Filtros en Cláusulas `ON`**: Filtrado previo de Clientes (`emp_id`), Artículos (`art_id`), Usuarios y Estado de Procesamiento (`ss_id`) en las uniones de las tablas `reparacion`, `empresas`, `articulos_vista` y `lote_stock` reduciendo tiempos de ejecución a **< 0.6 segundos**.

### 3. Filtros Avanzados e Interactivos
* **Límite de Rango de Fechas**: Control automático de rango no mayor a 2 meses (62 días).
* **Multi-Select de Clientes**: Desplegable con buscador para seleccionar uno o múltiples clientes simultáneamente.
* **Autobúsqueda de Artículos**: Campo de texto autocompletado en tiempo real.
* **Filtro de Usuario/s (Dataset 2)**: Entrada flexible de nombres de usuario separados por coma (ej: `ycabrera, jperez`).
* **Casilla "Solo Procesados OK (ss_id = 2)"**: Opción rápida para filtrar equipos con estado de procesamiento exitoso.

### 4. Módulo de Análisis de Tiempos (Opción A - Intra-Día Aislado por Técnico)
* **Tiempos Activos Reales**: Medición exacta del lapso transcurrido entre equipos procesados consecutivamente.
* **Descuentos Inteligentes**: Exclusión automática de horarios nocturnos (fuera de la jornada 08:00 a 18:00 hs), fines de semana (Sábados y Domingos) y feriados / días sin registros.
* **Aislamiento por Usuario**: Evaluación por técnico individual que evita solapamientos cuando trabajan múltiples personas en paralelo.
* **Indicadores KPI**: Tiempo Promedio por Equipo, Mediana (Percentil 50), Tiempo Mínimo y Tiempo Máximo.

### 5. Gráficos Estadísticos e Interactivos (Chart.js)
* **Evolución Diaria del Tiempo Promedio**: Gráfico de línea con gradiente visualizando minutos por equipo por fecha.
* **Ritmo por Hora del Día**: Histograma de volumen de equipos procesados de `00:00` a `23:00 hs`.
* **Rendimiento por Usuario**: Gráfico comparativo de barras con los tiempos medios por técnico.

### 6. Exportación Multiformato
* Exportación individual de Datasets 1 y 2 en archivos **CSV**.
* Generación de informes completos en **Microsoft Excel (`.xlsx`)** estructurados en 5 pestañas profesionales con `openpyxl`.

---

## 🛠️ Tecnología Utilizada

* **Backend**: Python 3.10+, Flask 3.0.3
* **Base de Datos**: MySQL, SQLAlchemy 2.0.31, PyMySQL 1.1.1
* **Procesamiento de Datos**: Pandas 2.2.2, NumPy
* **Generación de Excel**: openpyxl 3.1.5
* **Frontend**: HTML5, Vanilla CSS3 (Glassmorphism Dark Mode), FontAwesome 6, Chart.js

---

## 🚀 Instalación y Configuración

### 1. Requisitos Previos
* Python 3.10 o superior instalado.
* Acceso a servidor MySQL con la base de datos `cdr`.

### 2. Clonar / Descargar el Repositorio
```bash
git clone <url-del-repositorio>
cd analisis_data_cdr
```

### 3. Crear y Activar Entorno Virtual
```bash
python -m venv venv
source venv/bin/activate  # En Linux / macOS
# venv\Scripts\activate   # En Windows
```

### 4. Instalar Dependencias
```bash
pip install -r requirements.txt
```

### 5. Configurar Variables de Entorno (`.env`)
Crea un archivo `.env` en la raíz del proyecto con tus credenciales de MySQL:
```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_DATABASE=cdr
DB_USERNAME=tu_usuario_mysql
DB_PASSWORD=tu_contraseña_mysql
APP_PORT=8500
```

---

## 💻 Instalación como Servicio Systemd en Linux

El proyecto incluye instaladores automáticos para ejecutar la aplicación como un servicio daemon de fondo persistente:

### 1. Instalar y Activar Servicio Systemd
```bash
./install_service.sh
```

### 2. Administrar el Servicio
```bash
# Estado del servicio
sudo systemctl status analisis_data_cdr

# Reiniciar servicio
sudo systemctl restart analisis_data_cdr

# Detener servicio
sudo systemctl stop analisis_data_cdr

# Logs en vivo
sudo journalctl -u analisis_data_cdr -f
```

### 3. Desinstalar Servicio
```bash
./uninstall_service.sh
```

---

## ⚡ Ejecución Manual (Línea de Comandos)

### 1. Servidor de Producción con Gunicorn (1 Proceso, 4 Hilos)
```bash
gunicorn --workers 1 --threads 4 --bind 0.0.0.0:8500 app:app
```

### 2. Servidor de Desarrollo Flask
```bash
python app.py
```

Abre tu navegador web e ingresa a:
```
http://localhost:8500
```

---

## 📁 Estructura del Proyecto

```
analisis_data_cdr/
├── app.py                      # Servidor Flask principal y endpoints API
├── analytics.py                # Algoritmos de análisis de tiempos y exportador Excel
├── queries.py                  # Generación de SQLs optimizadas sargables
├── db.py                       # Conexión SQLAlchemy a MySQL
├── config.py                   # Carga de variables de entorno (.env)
├── requirements.txt            # Dependencias del proyecto
├── LICENSE                     # Licencia MIT
├── README.md                   # Documentación del proyecto
├── static/
│   ├── css/
│   │   └── style.css           # Estilos CSS Dark Glassmorphism
│   └── js/
│       └── main.js             # Lógica del cliente, renderizado e interacción Chart.js
├── templates/
│   ├── base.html               # Plantilla base HTML con CDNs de librerías
│   └── index.html              # Interfaz de usuario del dashboard
└── test_*.py                   # Scripts de pruebas unitarias y de integración
```

---

## 📄 Licencia

Este proyecto se distribuye bajo la licencia **MIT**. Consulta el archivo [LICENSE](LICENSE) para más detalles.
