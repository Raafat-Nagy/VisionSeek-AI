const tabs = [
  { id: 'text', label: 'Text Search' },
  { id: 'image', label: 'Image Search' },
  { id: 'hybrid', label: 'Hybrid Search' },
];

export function SearchTabs({ mode, onChange }) {
  return (
    <div className="tabs" role="tablist" aria-label="Search mode">
      {tabs.map((tab) => (
        <button
          key={tab.id}
          type="button"
          className={mode === tab.id ? 'tab active' : 'tab'}
          onClick={() => onChange(tab.id)}
        >
          {tab.label}
        </button>
      ))}
    </div>
  );
}
