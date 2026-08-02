import JSZip from 'jszip';
import { clientLogger } from '../utils/logger';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const SUPPORTED_EXTENSIONS = new Set(['.jpg', '.jpeg', '.png', '.bmp', '.webp']);


async function loggedFetch(url, options = {}) {
  const method = options.method || 'GET';
  const startedAt = performance.now();
  try {
    const response = await fetch(url, options);
    clientLogger.info('api_response', {
      method, url, status: response.status, durationMs: Math.round(performance.now() - startedAt),
    });
    return response;
  } catch (error) {
    clientLogger.error('api_network_error', { method, url, message: error.message });
    throw error;
  }
}

export { SUPPORTED_EXTENSIONS };

export function isSupportedImage(file) {
  const ext = '.' + file.name.split('.').pop().toLowerCase();
  return SUPPORTED_EXTENSIONS.has(ext);
}

/**
 * Analyse a list of File objects selected via a folder picker and return
 * per-file information so the UI can display a summary before uploading.
 */
export function analyseFolderFiles(files) {
  let supportedCount = 0;
  let unsupportedCount = 0;
  let totalSize = 0;
  const supported = [];
  const unsupported = [];

  for (const file of files) {
    totalSize += file.size;
    if (isSupportedImage(file)) {
      supportedCount++;
      supported.push(file);
    } else {
      unsupportedCount++;
      unsupported.push(file);
    }
  }

  // Derive a folder name from the first file's webkitRelativePath.
  const first = files[0];
  const folderName = first && first.webkitRelativePath
    ? first.webkitRelativePath.split('/')[0]
    : 'Selected folder';

  return { folderName, supportedCount, unsupportedCount, totalSize, supported, unsupported };
}

/**
 * Create a ZIP Blob from the given File objects, preserving their
 * webkitRelativePath directory structure.
 */
export async function createZipFromFiles(files) {
  const zip = new JSZip();

  for (const file of files) {
    const path = file.webkitRelativePath || file.name;
    const arrayBuffer = await file.arrayBuffer();
    zip.file(path, arrayBuffer);
  }

  return zip.generateAsync({ type: 'blob' });
}

async function parseResponse(response) {
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = Array.isArray(payload.detail)
      ? payload.detail.map((item) => item.msg).join(', ')
      : payload.detail || 'Request failed';
    throw new Error(message);
  }
  return payload;
}

export function imageUrl(path) {
  if (!path) return '';
  const normalized = path.replaceAll('\\', '/');
  const marker = 'data/images/';
  const index = normalized.indexOf(marker);
  const relative = index >= 0 ? normalized.slice(index + marker.length) : normalized.split('/').pop();
  // Preserve folder separators while encoding spaces, #, and non-ASCII file names.
  const encodedPath = relative.split('/').map(encodeURIComponent).join('/');
  return `${API_BASE_URL}/images/${encodedPath}`;
}

export async function getStats() {
  const response = await loggedFetch(`${API_BASE_URL}/stats`);
  return parseResponse(response);
}

export async function buildIndex() {
  const response = await loggedFetch(`${API_BASE_URL}/index/build`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({}),
  });
  return parseResponse(response);
}

export async function reloadIndex() {
  const response = await loggedFetch(`${API_BASE_URL}/index/reload`, {
    method: 'POST',
  });
  return parseResponse(response);
}

export async function searchText({ query, topK, threshold }) {
  const response = await loggedFetch(`${API_BASE_URL}/search/text`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      query,
      top_k: Number(topK),
      threshold: Number(threshold),
    }),
  });
  return parseResponse(response);
}

export async function searchImage({ image, topK, threshold }) {
  const formData = new FormData();
  formData.append('image', image);
  formData.append('top_k', Number(topK));
  formData.append('threshold', Number(threshold));

  const response = await loggedFetch(`${API_BASE_URL}/search/image`, {
    method: 'POST',
    body: formData,
  });
  return parseResponse(response);
}

export async function uploadDataset(blob, mode, onProgress) {
  const formData = new FormData();
  formData.append('file', blob, 'dataset.zip');
  formData.append('mode', mode);

  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    // The backend validates, indexes, and reloads as a single operation.
    const url = `${API_BASE_URL}/dataset/upload-and-index`;
    clientLogger.info('dataset_upload_started', { mode, bytes: blob.size });
    xhr.open('POST', url);

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && onProgress) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    };

    xhr.onload = () => {
      try {
        const payload = JSON.parse(xhr.responseText);
        if (xhr.status >= 200 && xhr.status < 300) {
          clientLogger.info('dataset_upload_completed', { status: xhr.status, uploaded: payload.uploaded_count });
          resolve(payload);
        } else {
          const detail = payload.detail || 'Upload failed';
          clientLogger.error('dataset_upload_failed', { status: xhr.status, detail });
          reject(new Error(Array.isArray(detail) ? detail.map((i) => i.msg).join(', ') : detail));
        }
      } catch {
        reject(new Error('Invalid response from server'));
      }
    };

    xhr.onerror = () => { clientLogger.error('dataset_upload_network_error'); reject(new Error('Network error during upload')); };
    xhr.onabort = () => { clientLogger.warn('dataset_upload_cancelled'); reject(new Error('Upload cancelled')); };
    xhr.send(formData);
  });
}

export async function searchHybrid({ image, text, imageWeight, topK, threshold }) {
  const formData = new FormData();
  formData.append('image', image);
  formData.append('text', text);
  formData.append('image_weight', Number(imageWeight));
  formData.append('top_k', Number(topK));
  formData.append('threshold', Number(threshold));

  const response = await loggedFetch(`${API_BASE_URL}/search/hybrid`, {
    method: 'POST',
    body: formData,
  });
  return parseResponse(response);
}
