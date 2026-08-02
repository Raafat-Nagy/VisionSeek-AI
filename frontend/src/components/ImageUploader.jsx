import { useRef, useState } from 'react';
import { useImagePreview } from '../hooks/useImagePreview';

export function ImageUploader({ file, onChange }) {
  const inputRef = useRef(null);
  const [dragActive, setDragActive] = useState(false);
  const preview = useImagePreview(file);

  const handleFiles = (files) => {
    const selected = files?.[0];
    if (selected) onChange(selected);
  };

  return (
    <div
      className={dragActive ? 'uploader dragActive' : 'uploader'}
      onDragOver={(event) => {
        event.preventDefault();
        setDragActive(true);
      }}
      onDragLeave={() => setDragActive(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragActive(false);
        handleFiles(event.dataTransfer.files);
      }}
    >
      <input
        ref={inputRef}
        type="file"
        accept="image/*"
        hidden
        onChange={(event) => handleFiles(event.target.files)}
      />
      {preview ? (
        <div className="previewBox">
          <img src={preview} alt="Selected query" />
          <div>
            <strong>{file.name}</strong>
            <span>{Math.round(file.size / 1024)} KB</span>
          </div>
        </div>
      ) : (
        <div className="uploadPrompt">
          <span className="uploadIcon">↑</span>
          <strong>Drop an image</strong>
          <span>or choose a file</span>
        </div>
      )}
      <button type="button" className="secondaryButton subtleButton" onClick={() => inputRef.current?.click()}>
        Choose Image
      </button>
    </div>
  );
}
