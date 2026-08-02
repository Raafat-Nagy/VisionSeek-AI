import { ImageUploader } from './ImageUploader';
import { SearchTabs } from './SearchTabs';

export function SearchForm({
  mode,
  values,
  onModeChange,
  onChange,
  onSubmit,
  onClear,
  loading,
}) {
  return (
    <section className="searchSurface">
      <SearchTabs mode={mode} onChange={onModeChange} />

      <form className={`searchForm ${mode}Mode`} onSubmit={onSubmit}>
        {mode === 'text' && (
          <div className="textSearchLayout animatedPane">
            <label className="field queryField">
              <span>Query</span>
              <textarea
                value={values.query}
                onChange={(event) => onChange('query', event.target.value)}
                placeholder="Describe the image you want to find..."
                rows={5}
              />
            </label>
          </div>
        )}

        {mode === 'image' && (
          <div className="imageSearchLayout animatedPane">
            <label className="field">
              <span>Query image</span>
              <ImageUploader file={values.image} onChange={(file) => onChange('image', file)} />
            </label>
          </div>
        )}

        {mode === 'hybrid' && (
          <div className="hybridSearchLayout animatedPane">
            <label className="field">
              <span>Query image</span>
              <ImageUploader file={values.image} onChange={(file) => onChange('image', file)} />
            </label>
            <label className="field queryField">
              <span>Text context</span>
              <textarea
                value={values.query}
                onChange={(event) => onChange('query', event.target.value)}
                placeholder="Add semantic context for the image..."
                rows={7}
              />
            </label>
          </div>
        )}

        <div className="controlBar">
          <label className="compactField">
            <span>Top-K</span>
            <input
              type="number"
              min="1"
              value={values.topK}
              onChange={(event) => onChange('topK', event.target.value)}
            />
          </label>

          <label className="compactField">
            <span>Threshold</span>
            <input
              type="number"
              min="-1"
              max="1"
              step="0.01"
              value={values.threshold}
              onChange={(event) => onChange('threshold', event.target.value)}
            />
          </label>

          {mode === 'hybrid' && (
            <label className="compactField weightField">
              <span>Image Weight {Number(values.imageWeight).toFixed(2)}</span>
              <input
                type="range"
                min="0"
                max="1"
                step="0.05"
                value={values.imageWeight}
                onChange={(event) => onChange('imageWeight', event.target.value)}
              />
            </label>
          )}

          <div className="actions">
            <button type="button" className="ghostButton" onClick={onClear} disabled={loading}>
              Clear
            </button>
            <button type="submit" className="primaryButton" disabled={loading}>
              {loading ? 'Searching...' : 'Search'}
            </button>
          </div>
        </div>
      </form>
    </section>
  );
}
