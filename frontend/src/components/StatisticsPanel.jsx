function StatItem({ label, value }) {
  return (
    <div>
      <span>{label}</span>
      <strong>{value ?? '—'}</strong>
    </div>
  );
}

export function StatisticsPanel({ stats, backendStats }) {
  return (
    <aside className="statsPanel">
      <h2>Run Stats</h2>
      <div className="statsGrid stackedStats">
        <StatItem label="Index Loaded" value={backendStats ? (backendStats.index_loaded ? 'Yes' : 'No') : '—'} />
        <StatItem label="Search Mode" value={stats?.mode} />
        <StatItem label="Search Time" value={stats ? `${stats.search_time_ms} ms` : undefined} />
        <StatItem label="Top-K" value={stats?.top_k} />
        <StatItem label="Threshold" value={stats?.threshold} />
        <StatItem label="Returned Results" value={stats?.returned_results} />
        <StatItem label="Index Size" value={backendStats?.index_size} />
      </div>
    </aside>
  );
}
