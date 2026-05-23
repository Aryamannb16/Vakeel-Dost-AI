import { useState, useEffect, useRef } from 'react';
import { LogOut, MessageSquare, Plus, Briefcase, ChevronDown, ChevronUp, Search, X, BarChart2 } from 'lucide-react';
import MatterPanel from './MatterPanel';
import UsageDashboard from './UsageDashboard';
import { conversationAPI } from '../api/client';

export default function Sidebar({ chats, currentChatId, onNewChat, onSelectChat, onSelectConversation }) {
  const [dbConversations, setDbConversations] = useState([]);
  const [showMatters, setShowMatters] = useState(true);
  const [showHistory, setShowHistory] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [searching, setSearching] = useState(false);
  const [showUsage, setShowUsage] = useState(false);
  const searchTimer = useRef(null);

  const user = (() => {
    try { return JSON.parse(localStorage.getItem('user') || '{}'); }
    catch { return {}; }
  })();

  const loadConversations = (q) => {
    conversationAPI.list(q || undefined)
      .then(r => setDbConversations(r.data))
      .catch(() => {});
  };

  useEffect(() => {
    loadConversations();
  }, [currentChatId]);

  const handleSearch = (val) => {
    setSearchQuery(val);
    clearTimeout(searchTimer.current);
    setSearching(true);
    searchTimer.current = setTimeout(() => {
      loadConversations(val.trim() || undefined);
      setSearching(false);
    }, 400);
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    window.location.href = '/login';
  };

  const initials = (user.name || 'A')
    .split(' ')
    .map(w => w[0])
    .join('')
    .toUpperCase()
    .slice(0, 2);

  const handleSelectConvo = async (convo) => {
    try {
      const { data } = await conversationAPI.get(convo.id);
      onSelectConversation?.(data);
    } catch (_) {}
  };

  return (
    <div className="sidebar">
      {showUsage && <UsageDashboard onClose={() => setShowUsage(false)} />}

      <div className="sidebar-header">
        <div className="sidebar-logo">Vakeel Dost <span>AI</span></div>
      </div>

      <button className="new-chat-btn" onClick={onNewChat}>
        <Plus size={15} />
        New Chat
      </button>

      {/* Matters Section */}
      <div className="sidebar-section">
        <button className="sidebar-section-toggle" onClick={() => setShowMatters(s => !s)}>
          <Briefcase size={13} />
          <span>Matters</span>
          {showMatters ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
        </button>
        {showMatters && <MatterPanel />}
      </div>

      {/* Recent Conversations */}
      <div className="sidebar-section" style={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column' }}>
        <button className="sidebar-section-toggle" onClick={() => setShowHistory(s => !s)}>
          <MessageSquare size={13} />
          <span>History</span>
          {showHistory ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
        </button>

        {showHistory && (
          <>
            <div className="history-search-row">
              <Search size={12} className="history-search-icon" />
              <input
                className="history-search-input"
                placeholder="Search conversations…"
                value={searchQuery}
                onChange={e => handleSearch(e.target.value)}
              />
              {searchQuery && (
                <button className="history-search-clear" onClick={() => handleSearch('')}>
                  <X size={11} />
                </button>
              )}
            </div>

            <div className="chat-history">
              {/* In-memory chats (current session, not yet synced) */}
              {!searchQuery && chats.map((chat) => (
                <div
                  key={chat.id}
                  className={`chat-history-item${chat.id === currentChatId ? ' active' : ''}`}
                  onClick={() => onSelectChat(chat.id)}
                >
                  <MessageSquare size={13} style={{ flexShrink: 0 }} />
                  <span className="item-label">{chat.label}</span>
                </div>
              ))}

              {/* Divider if both exist */}
              {!searchQuery && chats.length > 0 && dbConversations.length > 0 && (
                <div className="history-divider">saved</div>
              )}

              {/* DB-persisted conversations */}
              {dbConversations.map((c) => (
                <div
                  key={c.id}
                  className="chat-history-item"
                  onClick={() => handleSelectConvo(c)}
                >
                  <MessageSquare size={13} style={{ flexShrink: 0 }} />
                  <span className="item-label">{c.title}</span>
                </div>
              ))}

              {searching && (
                <div className="matter-empty" style={{ padding: '8px 12px' }}>Searching…</div>
              )}

              {!searching && dbConversations.length === 0 && chats.length === 0 && (
                <div className="matter-empty" style={{ padding: '8px 12px' }}>
                  {searchQuery ? 'No matches found.' : 'No history yet.'}
                </div>
              )}
            </div>
          </>
        )}
      </div>

      <div className="sidebar-footer">
        <button className="usage-btn" onClick={() => setShowUsage(true)} title="Usage analytics">
          <BarChart2 size={13} /> Usage
        </button>
        <div className="user-info">
          <div className="user-avatar">{initials}</div>
          <div className="user-details">
            <div className="user-name">{user.name || 'Advocate'}</div>
            <div className="user-plan">{user.plan || 'trial'} plan</div>
          </div>
          <button className="logout-btn" onClick={handleLogout} title="Sign out">
            <LogOut size={15} />
          </button>
        </div>
      </div>
    </div>
  );
}
