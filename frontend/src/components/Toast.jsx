import { useState, useCallback, useEffect, useRef } from 'react';
import { CheckCircle, XCircle, AlertCircle, X } from 'lucide-react';

// Module-level singleton so any component can trigger toasts
let _dispatch = null;

export function useToastDispatch() {
  return _dispatch;
}

export function toast(message, type = 'info', duration = 3500) {
  if (_dispatch) _dispatch({ message, type, duration });
}
toast.success = (msg, dur) => toast(msg, 'success', dur);
toast.error   = (msg, dur) => toast(msg, 'error',   dur);
toast.warn    = (msg, dur) => toast(msg, 'warn',    dur);

const ICONS = {
  success: <CheckCircle size={15} />,
  error:   <XCircle    size={15} />,
  warn:    <AlertCircle size={15} />,
  info:    <AlertCircle size={15} />,
};

export default function ToastContainer() {
  const [items, setItems] = useState([]);
  const counter = useRef(0);

  const dispatch = useCallback(({ message, type, duration }) => {
    const id = ++counter.current;
    setItems(prev => [...prev, { id, message, type }]);
    setTimeout(() => {
      setItems(prev => prev.filter(t => t.id !== id));
    }, duration || 3500);
  }, []);

  // Register dispatcher globally
  useEffect(() => { _dispatch = dispatch; return () => { _dispatch = null; }; }, [dispatch]);

  if (!items.length) return null;

  return (
    <div className="toast-container">
      {items.map(t => (
        <div key={t.id} className={`toast toast-${t.type}`}>
          <span className="toast-icon">{ICONS[t.type]}</span>
          <span className="toast-msg">{t.message}</span>
          <button className="toast-close" onClick={() =>
            setItems(prev => prev.filter(x => x.id !== t.id))
          }><X size={12} /></button>
        </div>
      ))}
    </div>
  );
}
