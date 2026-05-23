import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import client from '../api/client';

export default function ShareView() {
  const { token } = useParams();
  const [data, setData]     = useState(null);
  const [error, setError]   = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    client.get(`/api/share/${token}`)
      .then(r => setData(r.data))
      .catch(e => {
        const status = e.response?.status;
        if (status === 404) setError('This share link does not exist or has been revoked.');
        else if (status === 410) setError('This share link has expired.');
        else setError('Failed to load shared content.');
      })
      .finally(() => setLoading(false));
  }, [token]);

  if (loading) return (
    <div className="share-view-loading">
      <div className="share-spinner" />
      Loading shared content…
    </div>
  );

  if (error) return (
    <div className="share-view-error">
      <div className="share-error-icon">⚠</div>
      <h2>Link Unavailable</h2>
      <p>{error}</p>
    </div>
  );

  return (
    <div className="share-view-page">
      <div className="share-view-header">
        <div className="share-view-logo">Vakeel Dost <span>AI</span></div>
        <div className="share-view-label">{data.label}</div>
      </div>

      <div className="share-view-body">
        {data.resource === 'matter' && <MatterView matter={data.data} />}
        {data.resource === 'conversation' && <ConversationView convo={data.data} />}
      </div>

      <div className="share-view-footer">
        Shared via Vakeel Dost AI · Read-only view · Content may contain AI-generated text — verify before relying on it.
      </div>
    </div>
  );
}

function MatterView({ matter }) {
  const fields = [
    ['Client', matter.client_name],
    ['Type', matter.matter_type],
    ['Court', matter.court],
    ['Case Number', matter.case_number],
    ['Status', matter.status],
    ['Next Hearing', matter.next_hearing],
    ['Notes', matter.notes],
  ].filter(([, v]) => v);

  return (
    <div className="share-matter">
      <h2 className="share-matter-title">{matter.title}</h2>
      <div className="share-matter-fields">
        {fields.map(([label, val]) => (
          <div key={label} className="share-matter-field">
            <span className="smf-label">{label}</span>
            <span className="smf-value">{val}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function ConversationView({ convo }) {
  return (
    <div className="share-convo">
      <h2 className="share-convo-title">{convo.title}</h2>
      <div className="share-messages">
        {(convo.messages || []).map((msg, i) => (
          <div key={i} className={`share-msg share-msg-${msg.role}`}>
            <div className="share-msg-role">
              {msg.role === 'user' ? 'You' : 'Vakeel Dost AI'}
              {msg.mode && msg.role !== 'user' && (
                <span className="share-msg-mode">{msg.mode}</span>
              )}
            </div>
            <div className="share-msg-content">{msg.content}</div>
          </div>
        ))}
        {(!convo.messages || convo.messages.length === 0) && (
          <div className="share-empty">No messages in this conversation.</div>
        )}
      </div>
    </div>
  );
}
