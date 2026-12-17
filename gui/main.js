// gui/main.js
const { app, BrowserWindow, session } = require('electron');
const http = require('http');
const path = require('path');
const { spawn } = require('child_process');
const { isAppPage } = require('./security');

let mainWindow;
let pythonProcess;
const backendUrl = 'http://127.0.0.1:8000/health';

const webPreferences = {
  nodeIntegration: false,
  contextIsolation: true,
  sandbox: true,
  preload: path.join(__dirname, 'preload.js')
};

// Every window (including ones opened from ticker links) may show only the
// bundled dashboard page; other navigations and new windows are refused.
app.on('web-contents-created', (_event, contents) => {
  contents.setWindowOpenHandler(({ url }) =>
    isAppPage(url)
      ? { action: 'allow', overrideBrowserWindowOptions: { webPreferences } }
      : { action: 'deny' }
  );
  contents.on('will-navigate', (event, url) => {
    if (!isAppPage(url)) event.preventDefault();
  });
});

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    webPreferences
  });

  mainWindow.loadFile('ui/index.html');
}

function startPythonBackend() {
  // Путь к самому скрипту бэкенда
  const scriptPath = path.join(__dirname, 'backend', 'api.py');
  
  // Корень проекта (поднимаемся на один уровень выше из папки gui)
  const projectRoot = path.join(__dirname, '..'); 

  console.log("Starting Python Backend from root:", projectRoot);

  // ЗАПУСК: Добавляем { cwd: projectRoot }, чтобы Python "думал", 
  // что он запущен в корне, как и main.py
  pythonProcess = spawn('python', [scriptPath], { 
    cwd: projectRoot 
  });

  pythonProcess.stdout.on('data', (data) => {
    console.log(`Python: ${data}`);
  });

  pythonProcess.stderr.on('data', (data) => {
    console.error(`Python Error: ${data}`);
  });

  pythonProcess.on('error', (error) => {
    console.error('Python backend failed to start:', error);
  });

  pythonProcess.on('close', (code) => {
    if (code !== 0) {
      console.error(`Python backend exited with code ${code}`);
    }
  });
}

function backendIsReady() {
  return new Promise((resolve) => {
    const request = http.get(backendUrl, (response) => {
      let body = '';
      response.setEncoding('utf8');
      response.on('data', (chunk) => {
        body += chunk;
      });
      response.on('end', () => {
        try {
          resolve(response.statusCode === 200 && JSON.parse(body).status === 'ready');
        } catch {
          resolve(false);
        }
      });
    });

    request.setTimeout(1000, () => request.destroy());
    request.on('error', () => resolve(false));
  });
}

app.whenReady().then(async () => {
  // The dashboard needs no browser permissions (camera, USB, notifications...).
  session.defaultSession.setPermissionRequestHandler((_contents, _permission, callback) =>
    callback(false)
  );
  if (await backendIsReady()) {
    console.log('Using existing Python backend.');
  } else {
    startPythonBackend();
  }
  createWindow();
});

// Убиваем Python при закрытии окна
app.on('will-quit', () => {
  if (pythonProcess) {
    pythonProcess.kill();
  }
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});