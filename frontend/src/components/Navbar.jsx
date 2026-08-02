export function Navbar({ page, onNavigate }) {
  const links = [
    { id: 'search', label: 'Search' },
    { id: 'dataset', label: 'Dataset' },
    { id: 'about', label: 'About' },
  ];

  return (
    <header className="navbar">
      <button type="button" className="brand" onClick={() => onNavigate('search')}>
        <span className="brandMark">⌕</span>
        <span>CBIR Image Search</span>
      </button>

      <nav className="navLinks" aria-label="Primary navigation">
        {links.map((link) => (
          <button
            key={link.id}
            type="button"
            className={page === link.id ? 'navLink active' : 'navLink'}
            onClick={() => onNavigate(link.id)}
          >
            {link.label}
          </button>
        ))}
      </nav>
    </header>
  );
}
