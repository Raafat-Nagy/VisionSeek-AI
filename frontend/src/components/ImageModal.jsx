import { imageUrl } from '../api/search';

export function ImageModal({ result, onClose }) {
  if (!result) return null;
  const filename = result.image.split(/[\\/]/).pop();
  return (
    <div className="modalBackdrop" onClick={onClose} role="presentation">
      <div className="modal" onClick={(event) => event.stopPropagation()}>
        <button type="button" className="modalClose" onClick={onClose}>×</button>
        <img src={imageUrl(result.image)} alt={filename} />
        <div className="modalMeta">
          <strong>{filename}</strong>
          <span>Similarity {result.score.toFixed(4)}</span>
        </div>
      </div>
    </div>
  );
}
