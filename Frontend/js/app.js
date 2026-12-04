const API_BASE_URL = 'http://127.0.0.1:8000/api';
const PAGE_SIZE = 100;

const screenTitles = {
  dashboard: 'Dashboard',
  importar: 'Importación de datos',
  procesar: 'Procesamiento de datos',
  analisis: 'Análisis y visualización',
  ia: 'Inteligencia artificial',
  informes: 'Informes e historial',
};

let selectedFile = null;
let lastSuggestedName = '';

async function apiRequest(path, options = {}) {
  const { timeoutMs = 8000, ...requestOptions } = options;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...requestOptions,
      headers: {
        Accept: 'application/json',
        ...requestOptions.headers,
      },
      signal: controller.signal,
    });
    const responseText = await response.text();
    let payload = null;

    if (responseText) {
      try {
        payload = JSON.parse(responseText);
      } catch {
        payload = responseText;
      }
    }

    if (!response.ok) {
      const detail = payload && typeof payload === 'object'
        ? payload.detail
        : payload;
      const message = Array.isArray(detail)
        ? detail.map((item) => item.msg || JSON.stringify(item)).join('; ')
        : detail && typeof detail === 'object'
          ? JSON.stringify(detail)
          : detail;
      throw new Error(message || `La API respondió HTTP ${response.status}.`);
    }

    return payload;
  } catch (error) {
    if (error.name === 'AbortError') {
      throw new Error('Tiempo de espera agotado al conectar con FastAPI.');
    }
    if (error.message === 'Failed to fetch') {
      throw new Error('No se pudo conectar con FastAPI; revisa el backend y CORS.');
    }
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

async function fetchAll(path) {
  const items = [];
  let offset = 0;

  while (true) {
    const separator = path.includes('?') ? '&' : '?';
    const page = await apiRequest(
      `${path}${separator}limit=${PAGE_SIZE}&offset=${offset}`,
    );
    if (!Array.isArray(page)) {
      throw new Error(`La respuesta de ${path} no tiene el formato esperado.`);
    }

    items.push(...page);
    if (page.length < PAGE_SIZE) {
      return items;
    }
    offset += page.length;
  }
}

function setApiStatus(message, state) {
  const status = document.getElementById('apiStatus');
  status.textContent = message;
  status.classList.remove('api-online', 'api-offline');
  if (state) {
    status.classList.add(state);
  }
}

function setImportFeedback(message) {
  document.getElementById('importFeedback').textContent = message;
}

function formatMatchDate(value) {
  if (!value) {
    return 'Fecha no disponible';
  }

  const parsedDate = new Date(value);
  if (Number.isNaN(parsedDate.getTime())) {
    return 'Fecha no disponible';
  }

  return new Intl.DateTimeFormat('es', {
    day: '2-digit',
    month: 'short',
  }).format(parsedDate);
}

function renderRecentMatches(matches) {
  const container = document.getElementById('recentMatches');
  container.replaceChildren();

  if (matches.length === 0) {
    const emptyMessage = document.createElement('p');
    emptyMessage.className = 'muted';
    emptyMessage.textContent = 'La API no tiene partidos registrados.';
    container.append(emptyMessage);
    return;
  }

  matches.slice(0, 3).forEach((match) => {
    const row = document.createElement('div');
    row.className = 'row';

    const home = document.createElement('span');
    home.textContent = match.home_team || 'Local sin nombre';

    const score = document.createElement('b');
    const homeScore = Number.isInteger(match.home_score)
      ? match.home_score
      : '—';
    const awayScore = Number.isInteger(match.away_score)
      ? match.away_score
      : '—';
    score.textContent = `${homeScore} — ${awayScore}`;

    const away = document.createElement('span');
    away.className = 'muted';
    away.textContent = match.away_team || 'Visitante sin nombre';

    row.append(home, score, away);

    const date = document.createElement('small');
    date.className = 'muted';
    date.textContent = formatMatchDate(match.match_date);
    container.append(row, date);
  });
}

function showRecentMatchesMessage(message) {
  const container = document.getElementById('recentMatches');
  const status = document.createElement('p');
  status.className = 'muted';
  status.textContent = message;
  container.replaceChildren(status);
}

function renderGoalsChart(matches) {
  const chart = document.getElementById('goalsChart');
  const labels = document.getElementById('goalsLabels');
  chart.replaceChildren();
  labels.replaceChildren();

  const scoredMatches = matches
    .filter((match) => (
      Number.isInteger(match.home_score)
      && Number.isInteger(match.away_score)
      && match.home_score >= 0
      && match.away_score >= 0
    ))
    .slice(0, 7)
    .reverse();

  if (scoredMatches.length === 0) {
    labels.textContent = 'No hay marcadores disponibles en la API.';
    return;
  }

  const goalsByMatch = scoredMatches.map(
    (match) => match.home_score + match.away_score,
  );
  const maxGoals = Math.max(...goalsByMatch, 1);

  scoredMatches.forEach((match, index) => {
    const goals = goalsByMatch[index];
    const bar = document.createElement('div');
    bar.className = 'bar';
    bar.dataset.v = String(goals);
    bar.style.height = `${Math.max(8, (goals / maxGoals) * 100)}%`;
    bar.setAttribute(
      'aria-label',
      `${goals} goles, ${formatMatchDate(match.match_date)}`,
    );
    chart.append(bar);

    const label = document.createElement('span');
    label.textContent = formatMatchDate(match.match_date);
    labels.append(label);
  });
}

function renderMatchesSummary(matches) {
  const goals = matches.reduce((total, match) => {
    const homeScore = Number.isInteger(match.home_score)
      ? match.home_score
      : 0;
    const awayScore = Number.isInteger(match.away_score)
      ? match.away_score
      : 0;
    return total + homeScore + awayScore;
  }, 0);

  document.getElementById('totalMatches').textContent = String(matches.length);
  document.getElementById('matchesDetail').textContent = matches.length === PAGE_SIZE
    ? `Hasta ${PAGE_SIZE} partidos más recientes consultados.`
    : `${matches.length} partidos recibidos desde la API.`;
  document.getElementById('totalGoals').textContent = String(goals);
  renderRecentMatches(matches);
  renderGoalsChart(matches);
}

function setSelectOptions(select, placeholder, items, getLabel) {
  const placeholderOption = document.createElement('option');
  placeholderOption.value = '';
  placeholderOption.textContent = placeholder;

  const options = items.map((item) => {
    const option = document.createElement('option');
    option.value = String(item.id);
    option.textContent = getLabel(item);
    return option;
  });

  select.replaceChildren(placeholderOption, ...options);
}

async function loadCompetitions() {
  const select = document.getElementById('competitionSelect');
  try {
    const competitions = await fetchAll('/competitions');
    setSelectOptions(
      select,
      competitions.length ? 'Sin competición' : 'No hay competiciones registradas',
      competitions,
      (competition) => competition.name,
    );
    return competitions;
  } catch (error) {
    setSelectOptions(select, 'No se pudieron cargar las competiciones', [], () => '');
    setImportFeedback(`No se pudieron cargar las competiciones: ${error.message}`);
    throw error;
  }
}

async function loadSeasons(competitionId) {
  const select = document.getElementById('seasonSelect');
  if (!competitionId) {
    setSelectOptions(select, 'Sin temporada asignada', [], () => '');
    select.disabled = true;
    return;
  }

  select.disabled = true;
  setSelectOptions(select, 'Cargando temporadas...', [], () => '');

  try {
    const seasons = await fetchAll(
      `/seasons?competition_id=${encodeURIComponent(competitionId)}`,
    );
    setSelectOptions(
      select,
      seasons.length ? 'Sin temporada asignada' : 'No hay temporadas registradas',
      seasons,
      (season) => season.name,
    );
    select.disabled = false;
  } catch (error) {
    setSelectOptions(select, 'No se pudieron cargar las temporadas', [], () => '');
    setImportFeedback(`No se pudieron cargar las temporadas: ${error.message}`);
  }
}

async function refreshDashboard() {
  setApiStatus('API: conectando...', '');
  document.getElementById('totalMatches').textContent = '—';
  document.getElementById('totalGoals').textContent = '—';
  document.getElementById('totalTeams').textContent = '—';
  document.getElementById('lastUpdate').textContent = '—';
  document.getElementById('matchesDetail').textContent =
    'Consultando el backend...';
  document.getElementById('competitionsDetail').textContent =
    'Consultando el backend...';
  document.getElementById('dashboardSource').textContent =
    'Consultando datos reales de FastAPI...';
  showRecentMatchesMessage('Consultando el backend...');
  document.getElementById('goalsLabels').textContent =
    'Consultando el backend...';
  document.getElementById('goalsChart').replaceChildren();
  const updateDetail = document.getElementById('updateDetail');
  updateDetail.textContent = 'Consultando el backend...';

  try {
    const health = await apiRequest('/health');
    if (health.status !== 'online') {
      throw new Error('La API no informa que la base de datos esté conectada.');
    }
  } catch (error) {
    setApiStatus('API: no disponible', 'api-offline');
    updateDetail.textContent = error.message;
    document.getElementById('dashboardSource').textContent =
      'No se recibieron datos reales. Comprueba que FastAPI y PostgreSQL estén activos; las cifras no se sustituyen por datos ficticios.';
    document.getElementById('matchesDetail').textContent =
      'No se pudo consultar la API.';
    document.getElementById('competitionsDetail').textContent =
      'No se pudo consultar la API.';
    setSelectOptions(
      document.getElementById('competitionSelect'),
      'API no disponible',
      [],
      () => '',
    );
    setSelectOptions(
      document.getElementById('seasonSelect'),
      'API no disponible',
      [],
      () => '',
    );
    document.getElementById('seasonSelect').disabled = true;
    showRecentMatchesMessage('Sin conexión con la API; los partidos no están disponibles.');
    document.getElementById('goalsLabels').textContent =
      'Sin conexión con la API.';
    document.getElementById('goalsChart').replaceChildren();
    return;
  }

  setApiStatus('API: conectada', 'api-online');
  document.getElementById('lastUpdate').textContent = 'Ahora';
  updateDetail.textContent = new Intl.DateTimeFormat('es', {
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date());

  const [matchesResult, teamsResult, competitionsResult] = await Promise.allSettled([
    apiRequest(`/matches/?limit=${PAGE_SIZE}&offset=0`),
    fetchAll('/teams'),
    loadCompetitions(),
  ]);
  const partialErrors = [];

  if (matchesResult.status === 'fulfilled') {
    if (Array.isArray(matchesResult.value)) {
      renderMatchesSummary(matchesResult.value);
    } else {
      document.getElementById('matchesDetail').textContent =
        'La API devolvió un formato de partidos no reconocido.';
      showRecentMatchesMessage(
        'La API devolvió un formato de partidos no reconocido.',
      );
      document.getElementById('goalsLabels').textContent =
        'La respuesta de partidos no es válida.';
      partialErrors.push('partidos');
    }
  } else {
    document.getElementById('matchesDetail').textContent =
      `No se pudieron cargar: ${matchesResult.reason.message}`;
    showRecentMatchesMessage(
      `No se pudieron consultar partidos: ${matchesResult.reason.message}`,
    );
    document.getElementById('goalsLabels').textContent =
      'No se pudieron consultar los marcadores.';
    document.getElementById('goalsChart').replaceChildren();
    partialErrors.push('partidos');
  }

  if (teamsResult.status === 'fulfilled') {
    document.getElementById('totalTeams').textContent =
      String(teamsResult.value.length);
  } else {
    document.getElementById('totalTeams').textContent = '—';
    partialErrors.push('equipos');
  }

  if (competitionsResult.status === 'fulfilled') {
    document.getElementById('competitionsDetail').textContent =
      `${competitionsResult.value.length} competiciones consultadas.`;
  } else {
    document.getElementById('competitionsDetail').textContent =
      'No se pudieron cargar las competiciones.';
    partialErrors.push('competiciones');
  }

  if (partialErrors.length) {
    setApiStatus('API: datos parciales', 'api-offline');
    document.getElementById('dashboardSource').textContent =
      `Datos reales cargados parcialmente; falló la consulta de: ${partialErrors.join(', ')}.`;
  } else {
    document.getElementById('dashboardSource').textContent =
      `Datos consultados desde FastAPI. Los indicadores de partidos y goles se limitan a los ${PAGE_SIZE} partidos más recientes; el resto de módulos mantiene sus avisos de demostración.`;
  }
}

function showProcessingResult(result) {
  document.getElementById('processedTotal').textContent =
    String(result.total_rows);
  document.getElementById('processedImported').textContent =
    String(result.imported_rows);
  document.getElementById('processedRejected').textContent =
    String(result.rejected_rows);
  document.getElementById('processedDuplicates').textContent =
    String(result.duplicate_rows);

  const errors = Array.isArray(result.errors) && result.errors.length
    ? ` Errores: ${result.errors.slice(0, 5).join(' | ')}`
    : '';
  document.getElementById('processDetail').textContent =
    `Dataset ${result.dataset_id} · Estado: ${result.status}.${errors}`;
  document.getElementById('processResult').classList.remove('hidden');
}

function go(id, button) {
  const target = document.getElementById(id);
  if (!target || !target.classList.contains('screen')) {
    return;
  }

  document.querySelectorAll('.screen').forEach((screen) => {
    screen.classList.toggle('active', screen === target);
  });
  document.querySelectorAll('.side .nav').forEach((nav) => {
    nav.classList.toggle(
      'active',
      nav.dataset.screen === id || nav === button,
    );
  });

  const title = screenTitles[id] || 'Tacon Six';
  document.getElementById('topTitle').textContent = title;
  document.getElementById('crumb').textContent = title.toUpperCase();
  window.scrollTo(0, 0);
}

function enter() {
  if (!document.getElementById('age').checked) {
    document.getElementById('loginNotice').textContent =
      'Confirma que cumples la edad legal aplicable para entrar a la demostración.';
    return;
  }

  document.getElementById('login').classList.add('hidden');
  document.getElementById('app').classList.remove('hidden');
  refreshDashboard();
}

async function uploadDataset() {
  const fileInput = document.getElementById('file');
  const nameInput = document.getElementById('datasetName');
  const competitionId = document.getElementById('competitionSelect').value;
  const seasonId = document.getElementById('seasonSelect').value;
  const datasetType = document.getElementById('datasetType').value;
  const button = document.getElementById('uploadButton');

  if (!selectedFile) {
    setImportFeedback('Selecciona un archivo CSV o XLSX.');
    return;
  }
  if (!nameInput.value.trim()) {
    setImportFeedback('Escribe un nombre para el conjunto de datos.');
    nameInput.focus();
    return;
  }

  const formData = new FormData();
  formData.append('file', selectedFile);
  formData.append('name', nameInput.value.trim());
  formData.append('dataset_type', datasetType);
  if (competitionId) {
    formData.append('competition_id', competitionId);
  }
  if (seasonId) {
    formData.append('season_id', seasonId);
  }

  button.disabled = true;
  setImportFeedback('Subiendo el archivo a FastAPI...');

  try {
    const dataset = await apiRequest('/datasets/upload', {
      method: 'POST',
      body: formData,
      timeoutMs: 60000,
    });

    if (datasetType !== 'historical_results') {
      setImportFeedback(
        `Dataset ${dataset.id} cargado. El backend todavía solo procesa resultados históricos.`,
      );
      return;
    }

    setImportFeedback(`Dataset ${dataset.id} cargado. Procesando resultados históricos...`);
    const result = await apiRequest(`/datasets/${dataset.id}/process`, {
      method: 'POST',
      timeoutMs: 60000,
    });
    showProcessingResult(result);
    setImportFeedback(
      `Procesamiento terminado: ${result.imported_rows} partidos importados, ${result.rejected_rows} rechazados y ${result.duplicate_rows} duplicados.`,
    );
    go('procesar');
    await refreshDashboard();
  } catch (error) {
    setImportFeedback(`No se pudo completar la importación: ${error.message}`);
  } finally {
    button.disabled = false;
    if (fileInput.files.length) {
      fileInput.focus();
    }
  }
}

function downloadReport() {
  const csv = [
    'Indicador,Valor',
    'Datos,Demostración',
  ].join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'tacon-six-resumen-demostrativo.csv';
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

document.getElementById('file').addEventListener('change', (event) => {
  selectedFile = event.target.files[0] || null;
  const fileName = document.getElementById('fileName');
  const nameInput = document.getElementById('datasetName');

  if (!selectedFile) {
    fileName.textContent = 'Ningún archivo seleccionado.';
    if (nameInput.value === lastSuggestedName) {
      nameInput.value = '';
    }
    lastSuggestedName = '';
    return;
  }

  fileName.textContent = `Archivo seleccionado: ${selectedFile.name}`;
  const suggestedName = selectedFile.name.replace(/\.[^.]+$/, '');
  if (!nameInput.value || nameInput.value === lastSuggestedName) {
    nameInput.value = suggestedName;
  }
  lastSuggestedName = suggestedName;
});

document.getElementById('competitionSelect').addEventListener('change', (event) => {
  loadSeasons(event.target.value);
});

window.enter = enter;
window.go = go;
window.refreshDashboard = refreshDashboard;
window.uploadDataset = uploadDataset;
window.downloadReport = downloadReport;
