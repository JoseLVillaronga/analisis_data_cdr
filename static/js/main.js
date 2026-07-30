document.addEventListener('DOMContentLoaded', () => {
    checkDbConnection();
    initDefaultDates();
    loadEmpresas();
    loadArticulos();

    // Cerrar desplegables al hacer clic fuera
    document.addEventListener('click', (e) => {
        const clienteContainer = document.querySelector('.custom-select-container');
        const articuloContainer = document.querySelector('.autocomplete-container');

        if (clienteContainer && !clienteContainer.contains(e.target)) {
            document.getElementById('clienteDropdown').classList.add('hidden');
        }
        if (articuloContainer && !articuloContainer.contains(e.target)) {
            document.getElementById('articuloSuggestions').classList.add('hidden');
        }
    });
});

const MAX_DIAS_RANGO = 62; // Máximo 2 meses (62 días)
let empresasList = [];
let articulosList = [];

let activeTab = 'resumen'; // 'resumen', 'detalle' o 'analytics'
let datasetResumen = { columns: [], rows: [] };
let datasetDetalle = { columns: [], rows: [] };
let analyticsData = null;

// Instancias de Chart.js
let chartEvolucionInstance = null;
let chartVolumenInstance = null;
let chartUsuarioInstance = null;

function formatDate(d) {
    const yyyy = d.getFullYear();
    const mm = String(d.getMonth() + 1).padStart(2, '0');
    const dd = String(d.getDate()).padStart(2, '0');
    return `${yyyy}-${mm}-${dd}`;
}

function initDefaultDates() {
    const fechaFinInput = document.getElementById('fechaFin');
    const fechaInicioInput = document.getElementById('fechaInicio');

    const today = new Date();
    const twoMonthsAgo = new Date();
    twoMonthsAgo.setMonth(today.getMonth() - 2);

    if (!fechaFinInput.value) {
        fechaFinInput.value = formatDate(today);
    }
    if (!fechaInicioInput.value) {
        fechaInicioInput.value = formatDate(twoMonthsAgo);
    }

    validateRangeOnUI();
}

function validateRangeOnUI() {
    const fechaInicioInput = document.getElementById('fechaInicio');
    const fechaFinInput = document.getElementById('fechaFin');
    const warningBox = document.getElementById('dateWarning');
    const warningText = document.getElementById('dateWarningText');
    const submitBtn = document.getElementById('submitBtn');

    const inicioStr = fechaInicioInput.value;
    const finStr = fechaFinInput.value;

    if (!inicioStr || !finStr) return true;

    const inicio = new Date(inicioStr);
    const fin = new Date(finStr);

    if (fin < inicio) {
        warningText.innerText = 'La fecha de fin no puede ser anterior a la fecha de inicio.';
        warningBox.classList.remove('hidden');
        fechaInicioInput.classList.add('is-invalid');
        fechaFinInput.classList.add('is-invalid');
        if (submitBtn) submitBtn.disabled = true;
        return false;
    }

    const diffTime = fin - inicio;
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));

    if (diffDays > MAX_DIAS_RANGO) {
        warningText.innerText = `El rango seleccionado (${diffDays} días) excede el máximo permitido de 2 meses (62 días). Por favor reduce el rango.`;
        warningBox.classList.remove('hidden');
        fechaInicioInput.classList.add('is-invalid');
        fechaFinInput.classList.add('is-invalid');
        if (submitBtn) submitBtn.disabled = true;
        return false;
    }

    warningBox.classList.add('hidden');
    fechaInicioInput.classList.remove('is-invalid');
    fechaFinInput.classList.remove('is-invalid');
    if (submitBtn) submitBtn.disabled = false;
    return true;
}

async function checkDbConnection() {
    const dot = document.getElementById('dbStatusDot');
    const statusText = document.getElementById('dbStatusText');

    dot.className = 'status-indicator loading';
    statusText.innerText = 'Conectando...';

    try {
        const response = await fetch('/api/health');
        const data = await response.json();

        if (data.success) {
            dot.className = 'status-indicator connected';
            statusText.innerText = `Conectado (${data.database})`;
        } else {
            dot.className = 'status-indicator disconnected';
            statusText.innerText = 'Error de conexión';
        }
    } catch (err) {
        dot.className = 'status-indicator disconnected';
        statusText.innerText = 'Desconectado';
    }
}

/* ---------------- Carga e Interacción de Clientes ---------------- */

async function loadEmpresas() {
    try {
        const response = await fetch('/api/empresas');
        const data = await response.json();
        if (data.success) {
            empresasList = data.empresas;
            renderClienteOptions(empresasList);
        }
    } catch (err) {
        console.error('Error al cargar catálogo de empresas:', err);
    }
}

function renderClienteOptions(list) {
    const container = document.getElementById('clienteOptionsList');
    if (!list || list.length === 0) {
        container.innerHTML = '<div style="padding:10px; font-size:0.8rem; color:var(--text-muted);">Sin resultados</div>';
        return;
    }

    let html = '';
    list.forEach(emp => {
        html += `
            <label class="dropdown-option">
                <input type="checkbox" value="${emp.emp_id}" onchange="updateClienteLabel()">
                <span>${emp.emp_razon_social}</span>
            </label>
        `;
    });
    container.innerHTML = html;
}

function toggleClienteDropdown() {
    const dropdown = document.getElementById('clienteDropdown');
    dropdown.classList.toggle('hidden');
}

function filterClienteList() {
    const query = document.getElementById('clienteSearch').value.toLowerCase();
    const filtered = empresasList.filter(emp => emp.emp_razon_social.toLowerCase().includes(query));
    renderClienteOptions(filtered);
}

function selectAllClientes(select) {
    const checkboxes = document.querySelectorAll('#clienteOptionsList input[type="checkbox"]');
    checkboxes.forEach(cb => cb.checked = select);
    updateClienteLabel();
}

function getSelectedEmpIds() {
    const checkboxes = document.querySelectorAll('#clienteOptionsList input[type="checkbox"]:checked');
    return Array.from(checkboxes).map(cb => parseInt(cb.value));
}

function updateClienteLabel() {
    const selected = getSelectedEmpIds();
    const label = document.getElementById('clienteSelectLabel');

    if (selected.length === 0) {
        label.innerText = 'Todos los Clientes';
    } else if (selected.length === 1) {
        const emp = empresasList.find(e => e.emp_id === selected[0]);
        label.innerText = emp ? emp.emp_razon_social : '1 Cliente Seleccionado';
    } else {
        label.innerText = `${selected.length} Clientes Seleccionados`;
    }
}

/* ---------------- Carga e Interacción de Artículos ---------------- */

async function loadArticulos() {
    try {
        const response = await fetch('/api/articulos');
        const data = await response.json();
        if (data.success) {
            articulosList = data.articulos;
        }
    } catch (err) {
        console.error('Error al cargar catálogo de artículos:', err);
    }
}

function onArticuloInput() {
    const input = document.getElementById('articuloInput');
    const query = input.value.toLowerCase().trim();
    const suggestionsBox = document.getElementById('articuloSuggestions');
    const clearBtn = document.getElementById('clearArticuloBtn');
    const hiddenId = document.getElementById('selectedArtId');

    hiddenId.value = '';

    if (query.length > 0) {
        clearBtn.classList.remove('hidden');
    } else {
        clearBtn.classList.add('hidden');
    }

    if (query.length === 0) {
        suggestionsBox.classList.add('hidden');
        return;
    }

    const matches = articulosList.filter(art => art.articulo.toLowerCase().includes(query)).slice(0, 30);

    if (matches.length === 0) {
        suggestionsBox.innerHTML = '<div style="padding:10px; font-size:0.8rem; color:var(--text-muted);">Sin coincidencias</div>';
    } else {
        let html = '';
        matches.forEach(art => {
            html += `
                <div class="suggestion-item" onclick="selectArticulo(${art.art_id}, '${art.articulo.replace(/'/g, "\\'")}')">
                    ${art.articulo}
                </div>
            `;
        });
        suggestionsBox.innerHTML = html;
    }

    suggestionsBox.classList.remove('hidden');
}

function selectArticulo(artId, articuloNombre) {
    document.getElementById('articuloInput').value = articuloNombre;
    document.getElementById('selectedArtId').value = artId;
    document.getElementById('articuloSuggestions').classList.add('hidden');
    document.getElementById('clearArticuloBtn').classList.remove('hidden');
}

function clearArticuloSelection() {
    document.getElementById('articuloInput').value = '';
    document.getElementById('selectedArtId').value = '';
    document.getElementById('clearArticuloBtn').classList.add('hidden');
    document.getElementById('articuloSuggestions').classList.add('hidden');
}

function resetFilters() {
    initDefaultDates();
    selectAllClientes(false);
    clearArticuloSelection();
    const usuariosInput = document.getElementById('usuariosInput');
    if (usuariosInput) usuariosInput.value = '';
    const chk = document.getElementById('soloProcesadosOkInput');
    if (chk) chk.checked = false;
}

/* ---------------- Ejecución de Consultas para Ambos Datasets ---------------- */

async function fetchReparaciones() {
    if (!validateRangeOnUI()) return;

    const fechaInicio = document.getElementById('fechaInicio').value;
    const fechaFin = document.getElementById('fechaFin').value;
    const empIds = getSelectedEmpIds();
    const artId = document.getElementById('selectedArtId').value;
    const usuarios = document.getElementById('usuariosInput') ? document.getElementById('usuariosInput').value : '';
    const soloProcesadosOk = document.getElementById('soloProcesadosOkInput') ? document.getElementById('soloProcesadosOkInput').checked : false;

    const submitBtn = document.getElementById('submitBtn');
    const container = document.getElementById('tableContainer');

    submitBtn.disabled = true;
    submitBtn.classList.add('loading-btn');
    submitBtn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Ejecutando Consultas...';
    container.innerHTML = `
        <div class="empty-state">
            <i class="fa-solid fa-spinner fa-spin fa-3x"></i>
            <p>Ejecutando consultas MySQL y armando análisis de tiempos...</p>
        </div>
    `;

    try {
        const response = await fetch('/api/query/reparaciones', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                fecha_inicio: fechaInicio,
                fecha_fin: fechaFin,
                emp_ids: empIds,
                art_id: artId ? parseInt(artId) : null,
                usuarios: usuarios,
                solo_procesados_ok: soloProcesadosOk
            })
        });

        const data = await response.json();

        if (data.success) {
            // Guardar datasets y analíticas en memoria
            datasetResumen = { columns: data.resumen.columns, rows: data.resumen.data, count: data.resumen.row_count };
            datasetDetalle = { columns: data.detalle.columns, rows: data.detalle.data, count: data.detalle.row_count };
            analyticsData = data.analytics;

            // Actualizar Métricas KPI de Tiempos
            if (analyticsData && analyticsData.has_data) {
                document.getElementById('kpiAvgTime').innerText = analyticsData.avg_time_str;
                document.getElementById('kpiMedianTime').innerText = analyticsData.median_time_str;
                document.getElementById('kpiMinMaxTime').innerText = `${analyticsData.min_time_str} / ${analyticsData.max_time_str}`;
            } else {
                document.getElementById('kpiAvgTime').innerText = '0s';
                document.getElementById('kpiMedianTime').innerText = '0s';
                document.getElementById('kpiMinMaxTime').innerText = '0s / 0s';
            }

            document.getElementById('kpiEquiposDetalle').innerText = data.metrics.total_equipos_detalle.toLocaleString();
            document.getElementById('kpiSubtextDetalle').innerText = `${data.metrics.series_unicas} series / ${data.metrics.macs_unicas} macs`;

            // Badges en las pestañas
            document.getElementById('badgeResumenCount').innerText = data.resumen.row_count.toLocaleString();
            document.getElementById('badgeDetalleCount').innerText = data.detalle.row_count.toLocaleString();

            // SQLs generadas
            if (data.resumen.query_used) {
                document.getElementById('sqlResumenText').innerText = data.resumen.query_used;
            }
            if (data.detalle.query_used) {
                document.getElementById('sqlDetalleText').innerText = data.detalle.query_used;
            }

            // Habilitar botones de exportación
            document.getElementById('exportResumenBtn').disabled = data.resumen.row_count === 0;
            document.getElementById('exportDetalleBtn').disabled = data.detalle.row_count === 0;
            const exportAnalyticsBtn = document.getElementById('exportAnalyticsBtn');
            if (exportAnalyticsBtn) {
                exportAnalyticsBtn.disabled = !analyticsData || !analyticsData.has_data;
            }

            // Renderizar pestaña activa
            renderActiveTab();
        } else {
            alert('Error en las consultas: ' + data.error);
            container.innerHTML = `
                <div class="empty-state">
                    <i class="fa-solid fa-circle-exclamation fa-3x" style="color: var(--accent-red)"></i>
                    <p>Error al ejecutar las consultas: ${data.error}</p>
                </div>
            `;
        }
    } catch (err) {
        console.error('Error al realizar fetch:', err);
        alert('Error de comunicación con el servidor Flask.');
    } finally {
        submitBtn.disabled = false;
        submitBtn.classList.remove('loading-btn');
        submitBtn.innerHTML = '<i class="fa-solid fa-magnifying-glass"></i> Consultar Datasets';
    }
}

/* ---------------- Navegación por Pestañas (Tabs) ---------------- */

function switchTab(tabName) {
    activeTab = tabName;
    document.getElementById('tabResumenBtn').classList.toggle('active', tabName === 'resumen');
    document.getElementById('tabDetalleBtn').classList.toggle('active', tabName === 'detalle');
    document.getElementById('tabAnalyticsBtn').classList.toggle('active', tabName === 'analytics');

    const tableActions = document.getElementById('tableActionsContainer');
    const tableContainer = document.getElementById('tableContainer');
    const analyticsContainer = document.getElementById('analyticsContainer');

    if (tabName === 'analytics') {
        tableActions.classList.add('hidden');
        tableContainer.classList.add('hidden');
        analyticsContainer.classList.remove('hidden');
        renderCharts();
    } else {
        tableActions.classList.remove('hidden');
        tableContainer.classList.remove('hidden');
        analyticsContainer.classList.add('hidden');
        renderActiveTab();
    }
}

function renderActiveTab() {
    const dataset = activeTab === 'resumen' ? datasetResumen : datasetDetalle;
    displayFilteredRows(dataset.columns, dataset.rows);
}

function displayFilteredRows(columns, rows) {
    const container = document.getElementById('tableContainer');
    if (!rows || rows.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <i class="fa-solid fa-database fa-3x"></i>
                <p>No se encontraron registros para la pestaña seleccionada.</p>
            </div>
        `;
        return;
    }

    let tableHtml = '<table class="data-table"><thead><tr>';
    columns.forEach(col => {
        tableHtml += `<th>${col}</th>`;
    });
    tableHtml += '</tr></thead><tbody id="tableBody">';

    rows.forEach(row => {
        tableHtml += '<tr>';
        columns.forEach(col => {
            const val = row[col];
            const isQty = col.toLowerCase().includes('cantidad');
            const cellClass = isQty ? 'class="qty-cell"' : '';
            tableHtml += `<td ${cellClass}>${val !== null ? val : '<i>null</i>'}</td>`;
        });
        tableHtml += '</tr>';
    });

    tableHtml += '</tbody></table>';
    container.innerHTML = tableHtml;
}

function filterTable() {
    const query = document.getElementById('searchInput').value.toLowerCase();
    const dataset = activeTab === 'resumen' ? datasetResumen : datasetDetalle;

    if (!query) {
        displayFilteredRows(dataset.columns, dataset.rows);
        return;
    }

    const filtered = dataset.rows.filter(row => {
        return Object.values(row).some(val => 
            String(val).toLowerCase().includes(query)
        );
    });
    displayFilteredRows(dataset.columns, filtered);
}

/* ---------------- Renderizado de Gráficos con Chart.js ---------------- */

function renderCharts() {
    if (!analyticsData || !analyticsData.has_data) return;

    // Chart 1: Evolución del Tiempo Promedio por Día
    const ctxEvolucion = document.getElementById('chartEvolucionTiempos').getContext('2d');
    const labelsEvo = analyticsData.daily_evolution.map(d => d.fecha);
    const dataEvo = analyticsData.daily_evolution.map(d => d.avg_minutes);

    if (chartEvolucionInstance) chartEvolucionInstance.destroy();
    chartEvolucionInstance = new Chart(ctxEvolucion, {
        type: 'line',
        data: {
            labels: labelsEvo,
            datasets: [{
                label: 'Tiempo Promedio (Minutos)',
                data: dataEvo,
                borderColor: '#7C3AED',
                backgroundColor: 'rgba(124, 58, 237, 0.15)',
                fill: true,
                tension: 0.3,
                pointBackgroundColor: '#A7F3D0',
                pointRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#9CA3AF' } }
            },
            scales: {
                x: { ticks: { color: '#9CA3AF' }, grid: { color: 'rgba(255,255,255,0.05)' } },
                y: { ticks: { color: '#9CA3AF' }, grid: { color: 'rgba(255,255,255,0.05)' }, title: { display: true, text: 'Minutos por equipo', color: '#9CA3AF' } }
            }
        }
    });

    // Chart 2: Ritmo de Procesamiento por Hora del Día
    const ctxVolumen = document.getElementById('chartVolumenPorHora').getContext('2d');
    const labelsVol = analyticsData.hourly_volume.map(d => d.hora);
    const dataVol = analyticsData.hourly_volume.map(d => d.count);

    if (chartVolumenInstance) chartVolumenInstance.destroy();
    chartVolumenInstance = new Chart(ctxVolumen, {
        type: 'bar',
        data: {
            labels: labelsVol,
            datasets: [{
                label: 'Equipos Procesados',
                data: dataVol,
                backgroundColor: 'rgba(59, 130, 246, 0.6)',
                borderColor: '#3B82F6',
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#9CA3AF' } }
            },
            scales: {
                x: { ticks: { color: '#9CA3AF' }, grid: { color: 'rgba(255,255,255,0.05)' } },
                y: { ticks: { color: '#9CA3AF' }, grid: { color: 'rgba(255,255,255,0.05)' } }
            }
        }
    });

    // Chart 3: Tiempo Promedio por Usuario
    const ctxUsuario = document.getElementById('chartTiemposPorUsuario').getContext('2d');
    const labelsUser = analyticsData.user_performance.map(d => d.usuario);
    const dataUser = analyticsData.user_performance.map(d => d.avg_minutes);

    if (chartUsuarioInstance) chartUsuarioInstance.destroy();
    chartUsuarioInstance = new Chart(ctxUsuario, {
        type: 'bar',
        data: {
            labels: labelsUser,
            datasets: [{
                label: 'Minutos Promedio por Equipo',
                data: dataUser,
                backgroundColor: 'rgba(16, 185, 129, 0.6)',
                borderColor: '#10B981',
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#9CA3AF' } }
            },
            scales: {
                x: { ticks: { color: '#9CA3AF' }, grid: { color: 'rgba(255,255,255,0.05)' }, title: { display: true, text: 'Minutos promedio', color: '#9CA3AF' } },
                y: { ticks: { color: '#9CA3AF' }, grid: { color: 'rgba(255,255,255,0.05)' } }
            }
        }
    });
}

function toggleQueryBox() {
    const box = document.getElementById('queryBoxContainer');
    box.classList.toggle('hidden');
}

function exportDataset(type) {
    if (type === 'detalle') {
        window.location.href = '/api/export/detalle';
    } else if (type === 'analytics') {
        window.location.href = '/api/export/analytics';
    } else {
        window.location.href = '/api/export/resumen';
    }
}
