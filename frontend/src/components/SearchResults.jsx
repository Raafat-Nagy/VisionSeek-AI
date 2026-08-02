import { SearchCard } from './SearchCard';

export function SearchResults({ results, onPreview }) {
  if (!results) {
    return (
      <section className="resultsPanel emptyState">
        <h2>Start a search</h2>
        <p>Your semantic image matches will appear here.</p>
      </section>
    );
  }

  if (results.length === 0) {
    return (
      <section className="resultsPanel emptyState">
        <h2>No matches found</h2>
        <p>Try a broader query or lower the threshold.</p>
      </section>
    );
  }

  return (
    <section className="resultsPanel">
      <div className="sectionHeader">
        <h2>Results</h2>
        <span>{results.length} images</span>
      </div>
      <div className="resultsGrid">
        {results.map((result) => (
          <SearchCard key={`${result.image}-${result.score}`} result={result} onClick={onPreview} />
        ))}
      </div>
    </section>
  );
}
