import { useState } from 'react';
import { Copy, Download, Check, Link2 } from 'lucide-react';
import CitationCard from './CitationCard';
import { legalAPI } from '../api/client';
import { toast } from './Toast';

// Render markdown-like text as structured HTML
function RenderContent({ text }) {
  if (!text) return null;
  const lines = text.split('\n');
  const elements = [];
  let i = 0;

  while (i < lines.length) {
    const raw = lines[i];
    const s = raw.trim();

    if (!s) {
      elements.push(<div key={i} style={{ height: 6 }} />);
    } else if (s.startsWith('### ')) {
      elements.push(<h4 key={i} className="msg-h3">{inlineFormat(s.slice(4))}</h4>);
    } else if (s.startsWith('## ')) {
      elements.push(<h3 key={i} className="msg-h2">{inlineFormat(s.slice(3))}</h3>);
    } else if (s.startsWith('# ')) {
      elements.push(<h2 key={i} className="msg-h1">{inlineFormat(s.slice(2))}</h2>);
    } else if (/^[-•*]\s/.test(s)) {
      elements.push(<div key={i} className="msg-bullet">• {inlineFormat(s.slice(2).trim())}</div>);
    } else if (/^\d+\.\s/.test(s)) {
      elements.push(<div key={i} className="msg-numbered">{inlineFormat(s)}</div>);
    } else if (/^[✓✗⚠→►]\s/.test(s)) {
      elements.push(<div key={i} className="msg-bullet">{inlineFormat(s)}</div>);
    } else if (s.startsWith('---') || /^[━─=]{4,}$/.test(s)) {
      elements.push(<hr key={i} className="msg-hr" />);
    } else if (s === s.toUpperCase() && s.length > 4 && s.length < 80 && !/\d{4}/.test(s)) {
      elements.push(<div key={i} className="msg-section-heading">{s}</div>);
    } else {
      elements.push(<p key={i} className="msg-para">{inlineFormat(s)}</p>);
    }
    i++;
  }
  return <>{elements}</>;
}

function inlineFormat(text) {
  // Split on **bold** and *italic* markers
  const parts = text.split(/(\*\*.*?\*\*|\*[^*]+\*)/);
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**'))
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    if (part.startsWith('*') && part.endsWith('*'))
      return <em key={idx}>{part.slice(1, -1)}</em>;
    return part;
  });
}

export default function Message({ message }) {
  const [copied, setCopied] = useState(false);
  const [citations, setCitations] = useState(null);
  const [citLoading, setCitLoading] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const _triggerDownload = (blob, filename) => {
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.setAttribute('download', filename);
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  };

  const handleExport = async () => {
    try {
      const res = await legalAPI.export({
        response: message.content,
        document_type: message.document_type || 'research',
        sources: message.sources || [],
      });
      _triggerDownload(new Blob([res.data]), `vakeel-dost-${message.document_type || 'draft'}.docx`);
      toast.success('DOCX downloaded');
    } catch {
      toast.error('DOCX export failed');
    }
  };

  const handleExportPdf = async () => {
    try {
      const res = await legalAPI.exportPdf({
        response: message.content,
        document_type: message.document_type || 'research',
        sources: message.sources || [],
      });
      _triggerDownload(new Blob([res.data], { type: 'application/pdf' }), `vakeel-dost-${message.document_type || 'draft'}.pdf`);
      toast.success('PDF downloaded');
    } catch {
      toast.error('PDF export failed');
    }
  };

  const handleExtractCitations = async () => {
    if (citations) { setCitations(null); return; }
    setCitLoading(true);
    try {
      const res = await legalAPI.citations(message.content);
      setCitations(res.data.citations || []);
    } catch {
      setCitations([]);
    } finally {
      setCitLoading(false);
    }
  };

  if (message.role === 'user') {
    return (
      <div className="message-wrapper user">
        <div className="message-role-label">You</div>
        <div className="message-bubble user-bubble">{message.content}</div>
      </div>
    );
  }

  const cls = message.auto_classification;

  return (
    <div className="message-wrapper ai">
      <div className="message-role-label">
        Vakeel Dost AI
        {message.model_used && (
          <span className="model-tag">{message.model_used}</span>
        )}
        {cls && (
          <span className="auto-tag" title={cls.routing_note}>
            {cls.mode}{cls.document_type ? ` · ${cls.document_type}` : ''}
            {cls.practice_area && cls.practice_area !== 'general'
              ? ` · ${cls.practice_area.replace(/_/g, ' ')}`
              : ''}
          </span>
        )}
      </div>

      <div className="message-bubble ai-bubble">
        <RenderContent text={message.content} />
      </div>

      <div className="message-actions">
        <button className="action-btn" onClick={handleCopy}>
          {copied ? <Check size={13} /> : <Copy size={13} />}
          {copied ? 'Copied!' : 'Copy'}
        </button>
        <button className="action-btn" onClick={handleExport}>
          <Download size={13} />
          DOCX
        </button>
        <button className="action-btn" onClick={handleExportPdf}>
          <Download size={13} />
          PDF
        </button>
        <button className="action-btn" onClick={handleExtractCitations} disabled={citLoading}>
          <Link2 size={13} />
          {citLoading ? 'Extracting…' : citations ? 'Hide Citations' : 'Citations'}
        </button>
      </div>

      {citations !== null && (
        <div className="extracted-citations">
          {citations.length === 0 ? (
            <div className="cit-empty">No recognisable citations found.</div>
          ) : (
            <>
              <div className="cit-label">Extracted Citations ({citations.length})</div>
              <div className="cit-chips">
                {citations.map((c, i) => (
                  <a
                    key={i}
                    className={`cit-chip cit-${c.type}`}
                    href={c.search_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    title={`Search on IndianKanoon: ${c.text}`}
                  >
                    {c.text}
                  </a>
                ))}
              </div>
            </>
          )}
        </div>
      )}

      {message.sources && message.sources.length > 0 && (
        <div className="citations-section">
          <div className="citations-label">Sources</div>
          <div className="citations-grid">
            {message.sources.map((source, i) => (
              <CitationCard key={i} source={source} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
