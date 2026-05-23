import { useState, useEffect } from 'react';
import { Plus, Briefcase, Calendar, X, ChevronDown, ChevronUp, Pencil } from 'lucide-react';
import { matterAPI } from '../api/client';

const MATTER_TYPES = [
  'criminal', 'civil', 'family', 'commercial', 'constitutional',
  'consumer', 'labour', 'revenue', 'general',
];

function MatterForm({ initial, onSave, onCancel }) {
  const [form, setForm] = useState(initial || {
    title: '', client_name: '', matter_type: 'general',
    court: '', case_number: '', next_hearing: '', notes: '',
  });

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.title.trim()) return;
    await onSave(form);
  };

  return (
    <form className="matter-form" onSubmit={handleSubmit}>
      <input className="matter-input" placeholder="Matter title *" value={form.title}
        onChange={e => set('title', e.target.value)} required />
      <input className="matter-input" placeholder="Client name" value={form.client_name}
        onChange={e => set('client_name', e.target.value)} />
      <select className="matter-input" value={form.matter_type}
        onChange={e => set('matter_type', e.target.value)}>
        {MATTER_TYPES.map(t => <option key={t} value={t}>{t.charAt(0).toUpperCase() + t.slice(1)}</option>)}
      </select>
      <input className="matter-input" placeholder="Court" value={form.court}
        onChange={e => set('court', e.target.value)} />
      <input className="matter-input" placeholder="Case number" value={form.case_number}
        onChange={e => set('case_number', e.target.value)} />
      <input className="matter-input" type="date" title="Next hearing"
        value={form.next_hearing || ''} onChange={e => set('next_hearing', e.target.value)} />
      <textarea className="matter-input matter-notes" placeholder="Notes"
        value={form.notes} onChange={e => set('notes', e.target.value)} rows={2} />
      <div className="matter-form-actions">
        <button type="submit" className="matter-save-btn">Save</button>
        <button type="button" className="matter-cancel-btn" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

function MatterItem({ matter, onUpdate, onDelete }) {
  const [expanded, setExpanded] = useState(false);
  const [editing, setEditing] = useState(false);

  const handleSave = async (form) => {
    await onUpdate(matter.id, form);
    setEditing(false);
  };

  const isUpcoming = matter.next_hearing &&
    new Date(matter.next_hearing) >= new Date(new Date().toDateString());
  const isOverdue = matter.next_hearing &&
    new Date(matter.next_hearing) < new Date(new Date().toDateString());

  return (
    <div className={`matter-item ${matter.status}`}>
      {editing ? (
        <MatterForm initial={matter} onSave={handleSave} onCancel={() => setEditing(false)} />
      ) : (
        <>
          <div className="matter-item-header" onClick={() => setExpanded(e => !e)}>
            <Briefcase size={12} style={{ flexShrink: 0 }} />
            <span className="matter-title">{matter.title}</span>
            <div className="matter-item-actions">
              <button className="matter-icon-btn" onClick={e => { e.stopPropagation(); setEditing(true); }}>
                <Pencil size={11} />
              </button>
              <button className="matter-icon-btn danger" onClick={e => { e.stopPropagation(); onDelete(matter.id); }}>
                <X size={11} />
              </button>
              {expanded ? <ChevronUp size={11} /> : <ChevronDown size={11} />}
            </div>
          </div>

          {expanded && (
            <div className="matter-details">
              {matter.client_name && <div className="matter-detail-row">Client: {matter.client_name}</div>}
              {matter.court && <div className="matter-detail-row">Court: {matter.court}</div>}
              {matter.case_number && <div className="matter-detail-row">Case No: {matter.case_number}</div>}
              {matter.next_hearing && (
                <div className={`matter-detail-row hearing ${isOverdue ? 'overdue' : isUpcoming ? 'upcoming' : ''}`}>
                  <Calendar size={11} />
                  {isOverdue ? '⚠ OVERDUE: ' : 'Next Hearing: '}
                  {new Date(matter.next_hearing).toLocaleDateString('en-IN', {
                    day: '2-digit', month: 'short', year: 'numeric'
                  })}
                </div>
              )}
              {matter.notes && <div className="matter-detail-row notes">{matter.notes}</div>}
              <div className="matter-type-badge">{matter.matter_type}</div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

export default function MatterPanel() {
  const [matters, setMatters] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    matterAPI.list()
      .then(r => setMatters(r.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const handleCreate = async (form) => {
    const { data } = await matterAPI.create(form);
    setMatters(m => [data, ...m]);
    setShowForm(false);
  };

  const handleUpdate = async (id, form) => {
    const { data } = await matterAPI.update(id, form);
    setMatters(m => m.map(x => x.id === id ? data : x));
  };

  const handleDelete = async (id) => {
    await matterAPI.delete(id);
    setMatters(m => m.filter(x => x.id !== id));
  };

  const upcomingCount = matters.filter(m =>
    m.next_hearing && new Date(m.next_hearing) >= new Date(new Date().toDateString()) && m.status === 'active'
  ).length;

  return (
    <div className="matter-panel">
      <div className="matter-panel-header">
        <span className="matter-panel-title">
          Matters
          {upcomingCount > 0 && <span className="matter-badge">{upcomingCount}</span>}
        </span>
        <button className="matter-add-btn" onClick={() => setShowForm(s => !s)}>
          <Plus size={13} />
        </button>
      </div>

      {showForm && (
        <MatterForm onSave={handleCreate} onCancel={() => setShowForm(false)} />
      )}

      <div className="matter-list">
        {loading ? (
          <div className="matter-empty">Loading...</div>
        ) : matters.length === 0 && !showForm ? (
          <div className="matter-empty">No matters yet. Add your first case.</div>
        ) : (
          matters.map(m => (
            <MatterItem key={m.id} matter={m} onUpdate={handleUpdate} onDelete={handleDelete} />
          ))
        )}
      </div>
    </div>
  );
}
