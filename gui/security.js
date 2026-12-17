// gui/security.js
// Navigation rules for the Electron shell: the window may show only the
// bundled dashboard page (any query string, e.g. ?ticker=AAPL), nothing else.
const path = require('path');
const { pathToFileURL } = require('url');

const appPageUrl = pathToFileURL(path.join(__dirname, 'ui', 'index.html')).href;

function isAppPage(url) {
  let parsed;
  try {
    parsed = new URL(url);
  } catch {
    return false;
  }
  if (parsed.protocol !== 'file:') return false;
  parsed.search = '';
  parsed.hash = '';
  return parsed.href === appPageUrl;
}

module.exports = { appPageUrl, isAppPage };
