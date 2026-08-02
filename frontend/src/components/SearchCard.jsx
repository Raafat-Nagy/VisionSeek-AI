import { imageUrl } from '../api/search';

export function SearchCard({ result, onClick }) {
  const filename = result.image.split(/[\\/]/).pop();
  return (
    <button type="button" className="resultCard" onClick={() => onClick(result)}>
      <div className="resultImageWrap">
        <img src={imageUrl(result.image)} alt={filename} loading="lazy" />
        <span className="previewHint">Preview</span>
      </div>
      <div className="resultMeta">
        <strong title={filename}>{filename}</strong>
        <span>{result.score.toFixed(4)}</span>
      </div>
    </button>
  );
}
