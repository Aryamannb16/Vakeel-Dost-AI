export default function CitationCard({ source }) {
  const url = source.source_url ||
    (source.judgment_id ? `https://indiankanoon.org/doc/${source.judgment_id}/` : null);

  return (
    <a
      href={url || '#'}
      target={url ? '_blank' : '_self'}
      rel="noopener noreferrer"
      className="citation-card"
      onClick={!url ? (e) => e.preventDefault() : undefined}
      style={!url ? { cursor: 'default' } : {}}
    >
      <div className="citation-case-name">
        {source.case_name || source.title || 'Unknown Case'}
      </div>
      <div className="citation-meta">
        <span>{source.court || 'Unknown Court'}</span>
        {source.year && <span>· {source.year}</span>}
        {source.verified && (
          <span className="citation-verified">
            <span className="verified-dot" />
            Verified
          </span>
        )}
      </div>
    </a>
  );
}
