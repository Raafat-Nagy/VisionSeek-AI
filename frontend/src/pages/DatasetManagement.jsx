import { useState, useRef, useCallback } from 'react';
import {
  uploadDataset,
  createZipFromFiles,
  analyseFolderFiles,
} from '../api/search';

/* ---------- helpers ---------- */

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 ** 2) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 ** 2)).toFixed(1)} MB`;
}

/* ================================================================
   Main component
   ================================================================ */

export function DatasetManagement() {
  const [files, setFiles] = useState([]);
  const [folderInfo, setFolderInfo] = useState(null);
  const [mode, setMode] = useState('append');
  const [running, setRunning] = useState(false);
  const [progressMsg, setProgressMsg] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const inputRef = useRef(null);

  const resetAll = useCallback(() => {
    setFiles([]);
    setFolderInfo(null);
    setMode('append');
    setRunning(false);
    setProgressMsg('');
    setResult(null);
    setError(null);
    if (inputRef.current) inputRef.current.value = '';
  }, []);

  /* ---------------------------------------------------------------
     Folder picker
     --------------------------------------------------------------- */
  const handlePick = (e) => {
    const picked = Array.from(e.target.files || []);
    if (!picked.length) return;
    setResult(null);
    setError(null);
    setFolderInfo(analyseFolderFiles(picked));
    setFiles(picked);
  };

  /* ---------------------------------------------------------------
     Upload — single action that does everything
     --------------------------------------------------------------- */
  const handleUpload = async () => {
    if (!files.length || running) return;
    setError(null);
    setResult(null);
    setRunning(true);

    try {
      setProgressMsg('Uploading dataset…');
      const zipBlob = await createZipFromFiles(
        folderInfo ? folderInfo.supported : files,
      );

      setProgressMsg('Uploading, validating, and indexing dataset…');
      const uploadResp = await uploadDataset(zipBlob, mode, (pct) => {
        if (pct < 100) setProgressMsg(`Uploading dataset… ${pct}%`);
      });

      setProgressMsg('');
      setResult(uploadResp);
    } catch (err) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  };

  /* ===============================================================
     Render
     =============================================================== */

  /* ---- Success state ---- */
  if (result) {
    return (
      <main className="dmPage">
        <section className="dmCard dmSuccess">
          <div className="dmSuccessIcon">✓</div>
          <h2>Dataset Updated Successfully</h2>

          <div className="dmMetrics">
            <div className="dmMetric dmMetric--good">
              <strong>{result.uploaded_count ?? 0}</strong>
              <span>Uploaded Images</span>
            </div>
            <div className="dmMetric">
              <strong>{result.skipped_count ?? 0}</strong>
              <span>Skipped</span>
            </div>
            <div className="dmMetric">
              <strong>{result.invalid_count ?? 0}</strong>
              <span>Invalid</span>
            </div>
            <div className="dmMetric">
              <strong>{result.error_count ?? 0}</strong>
              <span>Errors</span>
            </div>
          </div>

          <div className="dmSuccessBadges">
            <span className="dmBadge">✓ Search Index Built</span>
            <span className="dmBadge">✓ Search Engine Refreshed</span>
          </div>

          <p className="dmReady">
            Status: <strong>Ready for Search</strong>
          </p>

          <button className="dmResetBtn" onClick={resetAll}>
            Done
          </button>
        </section>
      </main>
    );
  }

  /* ---- Default state ---- */
  return (
    <main className="dmPage">
      <section className="dmHero">
        <h1>Dataset Management</h1>
        <p>Import a folder of images to make them searchable.</p>
      </section>

      {error && (
        <div className="dmError">
          <span>⚠</span>
          <p>{error}</p>
          <button onClick={() => setError(null)} className="dmErrorClose">
            ✕
          </button>
        </div>
      )}

      {/* ---------------------------------------------------------------
          Section 1 — Select Dataset
          --------------------------------------------------------------- */}
      <section className="dmCard">
        <h2 className="dmSectionTitle">Select Dataset</h2>

        <label className="dmFolderPicker">
          <input
            ref={inputRef}
            type="file"
            webkitdirectory=""
            directory=""
            multiple
            onChange={handlePick}
            disabled={running}
          />
          <span className="dmFolderIcon">📁</span>
          <strong>Select Dataset Folder</strong>
        </label>

        {folderInfo && (
          <div className="dmFolderMeta">
            <span className="dmFolderName">
              📂 {folderInfo.folderName}
            </span>
            <span className="dmFolderStat">
              {folderInfo.supportedCount} image
              {folderInfo.supportedCount !== 1 ? 's' : ''} found
              {folderInfo.unsupportedCount > 0 &&
                ` (${folderInfo.unsupportedCount} unsupported)`}
              {' · '}
              {formatSize(folderInfo.totalSize)}
            </span>
            <span className="dmFolderFormats">
              Supported: jpg, jpeg, png, bmp, webp
            </span>
          </div>
        )}

        {/* Dataset Mode */}
        <div className="dmModeGroup">
          <label className={`dmModeOption ${mode === 'append' ? 'dmModeOption--on' : ''}`}>
            <input
              type="radio"
              name="mode"
              value="append"
              checked={mode === 'append'}
              onChange={() => setMode('append')}
              disabled={running}
            />
            <div>
              <strong>Append to existing dataset</strong>
              <small>Keep the current images and add the new ones.</small>
            </div>
          </label>

          <label className={`dmModeOption ${mode === 'replace' ? 'dmModeOption--on' : ''}`}>
            <input
              type="radio"
              name="mode"
              value="replace"
              checked={mode === 'replace'}
              onChange={() => setMode('replace')}
              disabled={running}
            />
            <div>
              <strong>Replace existing dataset</strong>
              <small>Delete all existing images, then upload only the new dataset.</small>
            </div>
          </label>
        </div>
      </section>

      {/* ---------------------------------------------------------------
          Section 2 — Upload & Process Dataset
          --------------------------------------------------------------- */}
      <section className="dmCard">
        <h2 className="dmSectionTitle">Process Dataset</h2>

        <button
          className="dmUploadBtn"
          onClick={handleUpload}
          disabled={running || !folderInfo}
        >
          Upload & Process
        </button>

        {running && (
          <div className="dmProgress">
            <div className="dmProgressBar">
              <div className="dmProgressFill" />
            </div>
            <p className="dmProgressMsg">{progressMsg}</p>
          </div>
        )}
      </section>
    </main>
  );
}
