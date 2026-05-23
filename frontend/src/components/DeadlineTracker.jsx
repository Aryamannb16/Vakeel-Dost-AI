import { useState, useEffect } from 'react';
import { Calendar, AlertTriangle, Clock, CheckCircle } from 'lucide-react';
import { matterAPI } from '../api/client';

function daysDiff(dateStr) {
  const today = new Date(new Date().toDateString());
  const d = new Date(dateStr);
  return Math.round((d - today) / (1000 * 60 * 60 * 24));
}

function DeadlineRow({ matter }) {
  const diff = daysDiff(matter.next_hearing);
  const dateStr = new Date(matter.next_hearing).toLocaleDateString('en-IN', {
    day: '2-digit', month: 'short', year: 'numeric',
  });

  let status, icon, cls;
  if (diff < 0) {
    status = `${Math.abs(diff)}d overdue`;
    icon = <AlertTriangle size={12} />;
    cls = 'dl-overdue';
  } else if (diff === 0) {
    status = 'TODAY';
    icon = <AlertTriangle size={12} />;
    cls = 'dl-today';
  } else if (diff <= 3) {
    status = `in ${diff}d`;
    icon = <Clock size={12} />;
    cls = 'dl-urgent';
  } else if (diff <= 14) {
    status = `in ${diff}d`;
    icon = <Clock size={12} />;
    cls = 'dl-soon';
  } else {
    status = `in ${diff}d`;
    icon = <CheckCircle size={12} />;
    cls = 'dl-ok';
  }

  return (
    <div className={`dl-row ${cls}`}>
      <div className="dl-icon">{icon}</div>
      <div className="dl-info">
        <div className="dl-matter-title">{matter.title}</div>
        {matter.court && <div className="dl-court">{matter.court}</div>}
      </div>
      <div className="dl-date-col">
        <div className="dl-date">{dateStr}</div>
        <div className="dl-status">{status}</div>
      </div>
    </div>
  );
}

export default function DeadlineTracker({ compact = false }) {
  const [matters, setMatters] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    matterAPI.list()
      .then(r => setMatters(r.data.filter(m => m.next_hearing && m.status === 'active')))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const sorted = [...matters].sort((a, b) =>
    new Date(a.next_hearing) - new Date(b.next_hearing)
  );

  const overdue = sorted.filter(m => daysDiff(m.next_hearing) < 0);
  const today   = sorted.filter(m => daysDiff(m.next_hearing) === 0);
  const upcoming = sorted.filter(m => daysDiff(m.next_hearing) > 0);

  const display = compact ? sorted.slice(0, 5) : sorted;

  if (loading) return null;
  if (display.length === 0) return null;

  return (
    <div className={`deadline-tracker ${compact ? 'compact' : ''}`}>
      <div className="dt-header">
        <Calendar size={13} />
        <span>Upcoming Hearings</span>
        {(overdue.length + today.length) > 0 && (
          <span className="dt-alert-badge">{overdue.length + today.length}</span>
        )}
      </div>
      <div className="dl-list">
        {display.map(m => <DeadlineRow key={m.id} matter={m} />)}
      </div>
    </div>
  );
}
