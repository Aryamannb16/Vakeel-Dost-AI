import { useState, useEffect } from 'react';
import { BarChart2, X, RefreshCw } from 'lucide-react';
import client from '../api/client';

export default function UsageDashboard({ onClose }) {
  const [data, setData]     = useState(null);
  const [days, setDays]     = useState(7);
  const [loading, setLoading] = useState(false);

  const load = (d) => {
    setLoading(true);
    client.get('/api/admin/usage', { params: { days: d } })
      .then(r => setData(r.data))
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(days); }, [days]);

  const maxCount = data
    ? Math.max(...(data.by_mode.map(r => r.queries)), 1)
    : 1;

  const maxDaily = data
    ? Math.max(...(data.daily.map(r => r.count)), 1)
    : 1;

  return (
    <div className="usage-overlay">
      <div className="usage-modal">
        <div className="usage-header">
          <BarChart2 size={16} />
          <span>Usage Dashboard</span>
          <div className="usage-header-right">
            <select
              className="usage-days-select"
              value={days}
              onChange={e => setDays(Number(e.target.value))}
            >
              <option value={7}>Last 7 days</option>
              <option value={14}>Last 14 days</option>
              <option value={30}>Last 30 days</option>
            </select>
            <button className="usage-refresh" onClick={() => load(days)} disabled={loading}>
              <RefreshCw size={13} className={loading ? 'spin' : ''} />
            </button>
            <button className="usage-close" onClick={onClose}><X size={15} /></button>
          </div>
        </div>

        {loading && !data && (
          <div className="usage-loading">Loading…</div>
        )}

        {data && (
          <div className="usage-body">
            <div className="usage-summary-row">
              <div className="usage-stat-card">
                <div className="usc-value">{data.total_queries.toLocaleString()}</div>
                <div className="usc-label">Total queries</div>
              </div>
              <div className="usage-stat-card">
                <div className="usc-value">{data.days}d</div>
                <div className="usc-label">Window</div>
              </div>
              <div className="usage-stat-card">
                <div className="usc-value">
                  {data.by_mode.length > 0
                    ? Math.round(data.by_mode.reduce((s, r) => s + r.avg_latency_ms, 0) / data.by_mode.length).toLocaleString()
                    : '—'}
                  <span className="usc-unit">ms</span>
                </div>
                <div className="usc-label">Avg latency</div>
              </div>
              <div className="usage-stat-card">
                <div className="usc-value">
                  {data.by_mode[0]?.mode?.replace('auto:', '') || '—'}
                </div>
                <div className="usc-label">Top mode</div>
              </div>
            </div>

            {/* Daily sparkline */}
            {data.daily.length > 0 && (
              <div className="usage-section">
                <div className="usage-section-title">Daily queries</div>
                <div className="usage-sparkline">
                  {data.daily.map((d, i) => (
                    <div key={i} className="spark-col" title={`${d.date}: ${d.count}`}>
                      <div
                        className="spark-bar"
                        style={{ height: `${Math.max(4, (d.count / maxDaily) * 60)}px` }}
                      />
                      <div className="spark-label">{d.date.slice(5)}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* By mode table */}
            <div className="usage-section">
              <div className="usage-section-title">By mode</div>
              <div className="usage-mode-list">
                {data.by_mode.map((r, i) => (
                  <div key={i} className="usage-mode-row">
                    <div className="umr-left">
                      <span className="umr-mode">{r.mode}</span>
                      <span className="umr-model">{r.model || '—'}</span>
                    </div>
                    <div className="umr-bar-wrap">
                      <div
                        className="umr-bar"
                        style={{ width: `${(r.queries / maxCount) * 100}%` }}
                      />
                    </div>
                    <div className="umr-right">
                      <span className="umr-count">{r.queries}</span>
                      <span className="umr-latency">{r.avg_latency_ms.toLocaleString()}ms</span>
                    </div>
                  </div>
                ))}
                {data.by_mode.length === 0 && (
                  <div className="usage-empty">No queries in this window.</div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
