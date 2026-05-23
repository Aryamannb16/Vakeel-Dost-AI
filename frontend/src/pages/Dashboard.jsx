import { useState, useEffect } from 'react';
import Sidebar from '../components/Sidebar';
import ChatWindow from '../components/ChatWindow';

export default function Dashboard() {
  const [chats, setChats] = useState([]);
  const [currentChatId, setCurrentChatId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [documentType, setDocumentType] = useState('auto');
  const [activeConversationId, setActiveConversationId] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const startNewChat = () => {
    const id = Date.now().toString();
    setCurrentChatId(id);
    setMessages([]);
    setActiveConversationId(null);
    setChats((prev) => [
      { id, label: 'New conversation', timestamp: new Date() },
      ...prev,
    ]);
  };

  const addMessage = (message) => {
    setMessages((prev) => [...prev, message]);
    if (message.role === 'user') {
      const label = message.content.slice(0, 38) + (message.content.length > 38 ? '...' : '');
      setChats((prev) =>
        prev.map((c) => (c.id === currentChatId ? { ...c, label } : c))
      );
    }
  };

  // Called when a DB conversation is created/found for the current chat
  const handleConversationSaved = ({ id, title }) => {
    setActiveConversationId(id);
    setChats(prev =>
      prev.map(c => c.id === currentChatId ? { ...c, label: title, dbId: id } : c)
    );
  };

  // Load a saved DB conversation into the chat window
  const handleSelectConversation = (convo) => {
    const id = Date.now().toString();
    setCurrentChatId(id);
    setActiveConversationId(convo.id);
    setChats(prev => [{ id, label: convo.title, dbId: convo.id }, ...prev]);
    const restored = (convo.messages || []).map((m, i) => ({
      id: i,
      role: m.role === 'assistant' ? 'ai' : 'user',
      content: m.content,
      sources: m.sources || [],
      model_used: m.model_used || '',
      auto_classification: m.auto_classification || null,
      document_type: m.mode || '',
    }));
    setMessages(restored);
    setSidebarOpen(false);
  };

  useEffect(() => { startNewChat(); }, []);

  return (
    <div className="app-layout" data-sidebar-open={sidebarOpen}>
      {sidebarOpen && (
        <div className="sidebar-overlay" onClick={() => setSidebarOpen(false)} />
      )}
      <Sidebar
        chats={chats}
        currentChatId={currentChatId}
        onNewChat={() => { startNewChat(); setSidebarOpen(false); }}
        onSelectChat={(id) => { setCurrentChatId(id); setMessages([]); setActiveConversationId(null); setSidebarOpen(false); }}
        onSelectConversation={handleSelectConversation}
        onClose={() => setSidebarOpen(false)}
      />
      <ChatWindow
        messages={messages}
        addMessage={addMessage}
        documentType={documentType}
        setDocumentType={setDocumentType}
        sessionId={currentChatId}
        conversationId={activeConversationId}
        onConversationSaved={handleConversationSaved}
        onMenuOpen={() => setSidebarOpen(true)}
      />
    </div>
  );
}
