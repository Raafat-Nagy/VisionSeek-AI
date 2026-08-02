import { useState } from 'react';
import { Navbar } from './components/Navbar';
import { About } from './pages/About';
import { DatasetManagement } from './pages/DatasetManagement';
import { Home } from './pages/Home';
import { clientLogger } from './utils/logger';
import './styles/global.css';

export default function App() {
  const [page, setPage] = useState('search');

  const renderPage = () => {
    if (page === 'dataset') return <DatasetManagement />;
    if (page === 'about') return <About />;
    return <Home />;
  };

  return (
    <div className="appShell">
      <Navbar page={page} onNavigate={(nextPage) => {
        clientLogger.info('navigation', { from: page, to: nextPage });
        setPage(nextPage);
      }} />
      <div className="pageTransition">{renderPage()}</div>
    </div>
  );
}
