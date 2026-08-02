export function LoadingSpinner() {
  return (
    <div className="spinnerWrap" aria-label="Loading">
      <div className="spinner" />
      <span>Searching visual memory...</span>
    </div>
  );
}
