import { useState } from 'react';
import { BookOpen, Search, X, ChevronDown, ChevronUp } from 'lucide-react';
import client from '../api/client';

export default function BareActsSearch({ onClose }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [expanded, setExpanded] = useState({});
  const [error, setError] = useState('');

  const handleSearch = async (e) => {
    e?.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError('');
    try {
      const { data } = await client.get('/api/bare-acts/search', { params: { q: query } });
      setResults(data.results || []);
      if ((data.results || []).length === 0) setError('No matching sections found.');
    } catch {
      setError('Search failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const toggle = (key) => setExpanded(prev => ({ ...prev, [key]: !prev[key] }));

  return (
    <div className="bare-acts-overlay">
      <div className="bare-acts-modal">
        <div className="bare-acts-header">
          <BookOpen size={16} />
          <span>Bare Acts &amp; Statutes</span>
          <button className="bare-acts-close" onClick={onClose}><X size={15} /></button>
        </div>

        <form className="bare-acts-search-row" onSubmit={handleSearch}>
          <input
            className="bare-acts-input"
            placeholder="Search sections, e.g. Section 302, bail, cheque dishonour…"
            value={query}
            onChange={e => setQuery(e.target.value)}
            autoFocus
          />
          <button className="bare-acts-search-btn" type="submit" disabled={loading}>
            <Search size={15} />
          </button>
        </form>

        <div className="bare-acts-results">
          {loading && <div className="bare-acts-loading">Searching…</div>}
          {error && <div className="bare-acts-error">{error}</div>}

          {results.map((r) => {
            const key = r.key || r.section;
            const open = !!expanded[key];
            return (
              <div key={key} className="bare-act-entry">
                <button className="bare-act-header" onClick={() => toggle(key)}>
                  <div className="bare-act-title-row">
                    <span className="bare-act-act">{r.act}</span>
                    <span className="bare-act-section">{r.section}</span>
                  </div>
                  <div className="bare-act-title">{r.title}</div>
                  {open ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                </button>
                {open && (
                  <div className="bare-act-text">
                    <pre>{r.text}</pre>
                    {r.tags?.length > 0 && (
                      <div className="bare-act-tags">
                        {r.tags.map(t => <span key={t} className="bare-act-tag">{t}</span>)}
                      </div>
                    )}
                    <button
                      className="bare-act-copy"
                      onClick={() => navigator.clipboard.writeText(`${r.act} — ${r.section}: ${r.title}\n\n${r.text}`)}
                    >
                      Copy
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
