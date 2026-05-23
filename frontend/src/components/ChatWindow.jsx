import { useState, useRef, useEffect } from 'react';
import { Send, Calculator, BookOpen, ClipboardList, FileDown, Menu } from 'lucide-react';
import Message from './Message';
import { legalAPI, conversationAPI } from '../api/client';
import { toast } from './Toast';
import FeeCalculator from './FeeCalculator';
import DeadlineTracker from './DeadlineTracker';
import BareActsSearch from './BareActsSearch';
import IntakeForm from './IntakeForm';

// All document types — grouped by mode
const DOC_TYPES = [
  // Auto-detect (default)
  { value: 'auto',       label: 'Auto-detect',          group: 'auto' },
  // Research & Analysis
  { value: 'research',   label: 'Legal Research',      group: 'research' },
  { value: 'analyse',    label: 'Judgment Analysis',   group: 'research' },
  // Drafting
  { value: 'bail',              label: 'Bail Application',     group: 'draft' },
  { value: 'anticipatory_bail', label: 'Anticipatory Bail',    group: 'draft' },
  { value: 'notice',            label: 'Legal Notice',         group: 'draft' },
  { value: 'written_statement', label: 'Written Statement',    group: 'draft' },
  { value: 'writ',              label: 'Writ Petition',        group: 'draft' },
  { value: 'affidavit',         label: 'Affidavit',            group: 'draft' },
  { value: 'notice_reply',      label: 'Reply to Notice',      group: 'draft' },
  { value: 'vakalatnama',       label: 'Vakalatnama',          group: 'draft' },
  // Strategy
  { value: 'strategy',   label: 'Case Strategy',       group: 'strategy' },
  { value: 'counter',    label: 'Counter Arguments',   group: 'strategy' },
  { value: 'sentencing', label: 'Sentencing Research', group: 'strategy' },
  // Procedure
  { value: 'procedure',  label: 'Procedure Guide',     group: 'procedure' },
  // Chat
  { value: 'chat',       label: 'General Chat',        group: 'chat' },
  // Document Review
  { value: 'review',         label: 'Contract Review',          group: 'review' },
  // Trial Tools
  { value: 'cross_examine',  label: 'Cross-Examination',        group: 'trial' },
  { value: 'hearing_prep',   label: 'Hearing Prep Notes',       group: 'trial' },
];

const DRAFT_TYPES = new Set([
  'bail', 'anticipatory_bail', 'notice', 'written_statement',
  'writ', 'affidavit', 'notice_reply', 'vakalatnama',
]);

const SUGGESTIONS = [
  'What are the grounds for bail in a murder case under Section 302 IPC?',
  'Draft a bail application for a client arrested under Section 138 NI Act.',
  'My client received a legal notice for cheque dishonour. What are the defences?',
  'What is the limitation period for filing a civil suit for recovery of money?',
];

// Route the query to the right backend endpoint based on document type
async function callLegalBrain(docType, query, sessionId) {
  const session_id = sessionId;

  if (docType === 'auto') {
    const { data } = await legalAPI.auto({ query, session_id });
    return data;
  }

  if (docType === 'research') {
    const { data } = await legalAPI.research({ query, session_id });
    return data;
  }
  if (docType === 'analyse') {
    const { data } = await legalAPI.analyse({ judgment_text: query, session_id });
    return data;
  }
  if (docType === 'strategy') {
    const { data } = await legalAPI.strategy({ facts: query, charges: '', session_id });
    return data;
  }
  if (docType === 'counter') {
    const { data } = await legalAPI.counter({ opposing_arguments: query, session_id });
    return data;
  }
  if (docType === 'sentencing') {
    const { data } = await legalAPI.sentencing({ offence: query, session_id });
    return data;
  }
  if (docType === 'procedure') {
    const { data } = await legalAPI.procedure({ action: query, session_id });
    return data;
  }
  if (docType === 'chat') {
    const { data } = await legalAPI.chat({ message: query, session_id });
    return data;
  }
  if (docType === 'review') {
    const { data } = await legalAPI.review({ document_text: query, session_id });
    return data;
  }
  if (docType === 'cross_examine') {
    const { data } = await legalAPI.crossExamine({ facts: query, witness_role: 'witness', session_id });
    return data;
  }
  if (docType === 'hearing_prep') {
    const { data } = await legalAPI.hearingPrep({ facts: query, session_id });
    return data;
  }
  // All draft types
  if (DRAFT_TYPES.has(docType)) {
    const { data } = await legalAPI.draft({
      document_type: docType,
      facts: query,
      session_id,
    });
    return data;
  }
  // Fallback to research
  const { data } = await legalAPI.research({ query, session_id });
  return data;
}

export default function ChatWindow({ messages, addMessage, documentType, setDocumentType, sessionId, conversationId, onConversationSaved, onMenuOpen }) {
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [activeConvoId, setActiveConvoId] = useState(conversationId || null);
  const [showFeeCalc, setShowFeeCalc] = useState(false);
  const [showBareActs, setShowBareActs] = useState(false);
  const [showIntake, setShowIntake] = useState(false);
  const bottomRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    setActiveConvoId(conversationId || null);
  }, [conversationId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const adjustHeight = () => {
    const ta = textareaRef.current;
    if (ta) { ta.style.height = 'auto'; ta.style.height = Math.min(ta.scrollHeight, 200) + 'px'; }
  };

  const handleSend = async () => {
    const query = input.trim();
    if (!query || loading) return;

    addMessage({ role: 'user', content: query, id: Date.now() });
    setInput('');
    if (textareaRef.current) textareaRef.current.style.height = 'auto';
    setLoading(true);

    try {
      const data = await callLegalBrain(documentType, query, sessionId);
      const aiMsg = {
        role: 'ai',
        content: data.response || data.draft || 'No response received.',
        sources: data.sources || [],
        document_type: data.document_type || documentType,
        session_id: data.session_id,
        model_used: data.model_used,
        auto_classification: data.auto_classification || null,
        id: Date.now(),
      };
      addMessage(aiMsg);

      // Persist to DB conversation
      try {
        let convoId = activeConvoId;
        if (!convoId) {
          const { data: convo } = await conversationAPI.create({ title: query.slice(0, 80) });
          convoId = convo.id;
          setActiveConvoId(convoId);
          onConversationSaved?.({ id: convoId, title: convo.title });
        }
        await conversationAPI.addMessage(convoId, {
          role: 'user', content: query, mode: documentType,
        });
        await conversationAPI.addMessage(convoId, {
          role: 'assistant',
          content: aiMsg.content,
          mode: data.mode || documentType,
          model_used: data.model_used || '',
          sources: data.sources || [],
          auto_classification: data.auto_classification || null,
        });
      } catch (_) {
        // Conversation save is best-effort — don't break UX if it fails
      }
    } catch (err) {
      addMessage({
        role: 'ai',
        content: err.response?.data?.detail || 'Something went wrong. Please try again.',
        sources: [],
        id: Date.now(),
        error: true,
      });
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
  };

  const handleExportChat = async () => {
    if (!messages.length) return;
    try {
      const exportMsgs = messages.map(m => ({
        role: m.role === 'ai' ? 'assistant' : m.role,
        content: m.content,
      }));
      const res = await legalAPI.exportConversation({
        messages: exportMsgs,
        title: 'Vakeel Dost Conversation',
      });
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }));
      const a = document.createElement('a');
      a.href = url;
      a.setAttribute('download', 'vakeel-dost-conversation.pdf');
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      toast.success('Conversation exported as PDF');
    } catch {
      toast.error('Conversation export failed');
    }
  };

  const handleIntakeSubmit = (query, area) => {
    setInput(query);
    // map intake area to doc type
    const MAP = {
      s138: 'research', bail: 'bail', divorce: 'draft',
      dv: 'draft', mact: 'research', consumer: 'research',
      quashing: 'writ', writ: 'writ',
    };
    if (MAP[area]) setDocumentType(MAP[area]);
  };

  return (
    <div className="main-area">
      {showFeeCalc && <FeeCalculator onClose={() => setShowFeeCalc(false)} />}
      {showBareActs && <BareActsSearch onClose={() => setShowBareActs(false)} />}
      {showIntake && <IntakeForm onClose={() => setShowIntake(false)} onSubmit={handleIntakeSubmit} />}

      <div className="top-bar">
        <button className="mobile-menu-btn" onClick={onMenuOpen} aria-label="Open menu">
          <Menu size={20} />
        </button>

        <select
          className="doc-type-select"
          value={documentType}
          onChange={(e) => setDocumentType(e.target.value)}
        >
          {DOC_TYPES.map((t) => (
            <option key={t.value} value={t.value}>{t.label}</option>
          ))}
        </select>

        <button className="fee-calc-trigger" onClick={() => setShowFeeCalc(true)} title="Court Fee Calculator">
          <Calculator size={14} />
          Fee Calc
        </button>

        <button className="fee-calc-trigger" onClick={() => setShowBareActs(true)} title="Bare Acts Search">
          <BookOpen size={14} />
          Bare Acts
        </button>

        <button className="fee-calc-trigger" onClick={() => setShowIntake(true)} title="Client Intake Form">
          <ClipboardList size={14} />
          Intake
        </button>

        {messages.length > 0 && (
          <button className="fee-calc-trigger" onClick={handleExportChat} title="Export full conversation as PDF">
            <FileDown size={14} />
            Export Chat
          </button>
        )}

        <div className="privacy-badge">
          <div className="privacy-dot" />
          Client details protected
        </div>
      </div>

      <DeadlineTracker compact />

      <div className="messages-area">
        {messages.length === 0 ? (
          <div className="empty-state">
            <h2>Vakeel Dost AI</h2>
            <p>Your AI legal assistant. Ask a question or select a document type to draft.</p>
            <div className="empty-suggestions">
              {SUGGESTIONS.map((s, i) => (
                <button key={i} className="suggestion-chip" onClick={() => setInput(s)}>
                  {s}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg) => <Message key={msg.id} message={msg} />)
        )}

        {loading && (
          <div className="message-wrapper ai" style={{ maxWidth: 820, margin: '0 auto', width: '100%' }}>
            <div className="message-role-label">Vakeel Dost AI</div>
            <div className="typing-indicator">
              <div className="typing-dot" />
              <div className="typing-dot" />
              <div className="typing-dot" />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <div className="input-area">
        <div className="input-wrapper">
          <textarea
            ref={textareaRef}
            className="input-box"
            placeholder="Type your legal query... (Shift+Enter for new line)"
            value={input}
            onChange={(e) => { setInput(e.target.value); adjustHeight(); }}
            onKeyDown={handleKeyDown}
            rows={1}
          />
          <button className="send-btn" onClick={handleSend} disabled={!input.trim() || loading}>
            <Send size={18} />
          </button>
        </div>
        <div className="input-hint">
          Vakeel Dost AI can make mistakes. Always verify citations before filing.
        </div>
      </div>
    </div>
  );
}
