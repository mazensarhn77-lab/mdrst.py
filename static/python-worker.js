/* Same-origin worker avoids blob-worker restrictions in some mobile browsers. */
const PYODIDE_CDNS = [
  'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/',
  'https://fastly.jsdelivr.net/pyodide/v314.0.8/full/',
  'https://gcore.jsdelivr.net/pyodide/v314.0.8/full/'
];
let pyodidePromise = null;

async function initializePyodide() {
  const failures = [];
  let loaderLoaded = false;
  for (const indexURL of PYODIDE_CDNS) {
    try {
      // If a CDN is unreachable, importScripts throws synchronously. Try the next mirror.
      if (!loaderLoaded) {
        importScripts(indexURL + 'pyodide.js');
        loaderLoaded = true;
      }
      // Reuse the loader but try fetching runtime assets from each mirror in turn.
      return await loadPyodide({ indexURL });
    } catch (error) {
      failures.push(indexURL + ' ' + String(error));
    }
  }
  throw new Error('تعذر تحميل محرك بايثون من مرايا CDN المتاحة. تحقق من اتصال الإنترنت أو قيود الشبكة. ' + failures.join(' | '));
}

pyodidePromise = initializePyodide();
pyodidePromise.then(() => postMessage({ type: 'ready' }))
  .catch(error => postMessage({ type: 'load-error', message: String(error) }));

onmessage = async event => {
  const { id, code } = event.data;
  try {
    const pyodide = await pyodidePromise;
    pyodide.setStdout({ batched: text => postMessage({ type: 'output', id, text }) });
    pyodide.setStderr({ batched: text => postMessage({ type: 'output', id, text }) });
    await pyodide.runPythonAsync(code);
    postMessage({ type: 'done', id });
  } catch (error) {
    postMessage({ type: 'error', id, message: String(error) });
  }
};
