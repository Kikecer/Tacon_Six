
import { useState } from 'react';

const titles = {
  dashboard: 'Dashboard',
  importar: 'Importación de datos',
  procesar: 'Procesamiento de datos',
  analisis: 'Análisis y visualización',
  ia: 'Inteligencia artificial',
  informes: 'Informes e historial'
};

function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [ageConfirmed, setAgeConfirmed] = useState(false);
  const [activeScreen, setActiveScreen] = useState('dashboard');
  const [selectedFile, setSelectedFile] = useState(null);

  // Confirmación de edad e ingreso
  function enter() {
    if (!ageConfirmed) {
      alert('Confirma que cumples la edad legal aplicable para continuar.');
      return;
    }

    setIsLoggedIn(true);
  }

  // Navegación entre pantallas
  function go(id) {
    setActiveScreen(id);
    window.scrollTo(0, 0);
  }

  // Selección de archivo
  function handleFileChange(event) {
    const file = event.target.files[0];
    setSelectedFile(file || null);
  }

  // Importación de archivo
  function fakeImport() {
    if (!selectedFile) {
      alert('Selecciona un archivo CSV o Excel de prueba.');
      return;
    }

    alert('Archivo recibido en la demo. En la versión real se validará en FastAPI.');
    go('procesar');
  }

  // Descarga del informe
  function downloadReport() {
    const csv = [
      'Indicador,Valor',
      'Partidos analizados,1284',
      'Goles registrados,3672',
      'Equipos disponibles,32'
    ].join('\n');

    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);

    const link = document.createElement('a');
    link.href = url;
    link.download = 'tacon-six-resumen.csv';
    document.body.appendChild(link);
    link.click();
    link.remove();

    URL.revokeObjectURL(url);
  }

  // Pantalla de acceso
  if (!isLoggedIn) {
    return (
      <div id="login">
        <h1>Bienvenido</h1>

        <label>
          <input
            type="checkbox"
            checked={ageConfirmed}
            onChange={(e) => setAgeConfirmed(e.target.checked)}
          />
          Confirmo que cumplo la edad legal aplicable para continuar.
        </label>

        <button onClick={enter}>
          Entrar
        </button>
      </div>
    );
  }

  // Aplicación principal
  return (
    <div id="app">

      <header>
        <h1>{titles[activeScreen]}</h1>
        <p>{titles[activeScreen].toUpperCase()}</p>
      </header>

      <nav>
        {Object.entries(titles).map(([id, title]) => (
          <button
            key={id}
            className={`nav ${activeScreen === id ? 'active' : ''}`}
            onClick={() => go(id)}
          >
            {title}
          </button>
        ))}
      </nav>

      <main>
        {activeScreen === 'dashboard' && (
          <section className="screen active">
            <h2>Dashboard</h2>
            <p>Bienvenido al panel principal.</p>
          </section>
        )}

        {activeScreen === 'importar' && (
          <section className="screen active">
            <h2>Importación de datos</h2>

            <input
              type="file"
              id="file"
              accept=".csv,.xlsx,.xls"
              onChange={handleFileChange}
            />

            <p>
              {selectedFile
                ? selectedFile.name
                : 'Ningún archivo seleccionado.'}
            </p>

            <button onClick={fakeImport}>
              Importar archivo
            </button>
          </section>
        )}

        {activeScreen === 'procesar' && (
          <section className="screen active">
            <h2>Procesamiento de datos</h2>
            <p>Aquí se procesarán los datos importados.</p>
          </section>
        )}

        {activeScreen === 'analisis' && (
          <section className="screen active">
            <h2>Análisis y visualización</h2>
            <p>Aquí aparecerán los análisis y gráficos.</p>
          </section>
        )}

        {activeScreen === 'ia' && (
          <section className="screen active">
            <h2>Inteligencia artificial</h2>
            <p>Aquí estarán las herramientas de IA.</p>
          </section>
        )}

        {activeScreen === 'informes' && (
          <section className="screen active">
            <h2>Informes e historial</h2>

            <button onClick={downloadReport}>
              Descargar informe CSV
            </button>
          </section>
        )}
      </main>

    </div>
  );
}

export default App;
