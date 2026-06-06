import React, { useState, useEffect } from 'react';
import { Bell, Check, Eye, Filter, Send } from 'lucide-react';
import api from '../api/client';

export default function Alerts() {
  const [alerts, setAlerts] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [severity, setSeverity] = useState('');
  const [page, setPage] = useState(1);

  useEffect(() => { loadAlerts(); }, [severity, page]);

  const loadAlerts = async () => {
    setLoading(true);
    try {
      const params = { page, page_size: 20 };
      if (severity) params.severity = severity;
      const data = await api.getAlerts(params);
      setAlerts(data?.alerts || []);
      setTotal(data?.total || 0);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  };

  const markRead = async (id) => {
    await api.updateAlert(id, { is_read: true, status: 'read' });
    loadAlerts();
  };

  const acknowledge = async (id) => {
    await api.updateAlert(id, { status: 'acknowledged', action_taken: 'Acknowledged via dashboard' });
    loadAlerts();
  };

  const dispatch = async () => {
    await api.dispatchAlerts();
    loadAlerts();
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Alerts</h1>
          <p className="text-slate-400 text-sm mt-1">{total} total alerts</p>
        </div>
        <div className="flex gap-3">
          <select value={severity} onChange={(e) => { setSeverity(e.target.value); setPage(1); }}
            className="input-field text-sm">
            <option value="">All Severities</option>
            <option value="critical">Critical</option>
            <option value="important">Important</option>
            <option value="informational">Informational</option>
          </select>
          <button onClick={dispatch} className="btn-primary text-sm flex items-center gap-2">
            <Send className="w-4 h-4" /> Dispatch Pending
          </button>
        </div>
      </div>

      <div className="space-y-3">
        {loading ? (
          <div className="text-center py-12 text-slate-400 animate-pulse">Loading alerts...</div>
        ) : alerts.length === 0 ? (
          <div className="card text-center py-12 text-slate-500">No alerts found</div>
        ) : alerts.map(a => (
          <div key={a.id} className={`card flex items-start gap-4 ${!a.is_read ? 'border-l-4 border-l-blue-500' : ''}`}>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <span className={`badge-${a.severity}`}>{a.severity}</span>
                <span className="text-xs text-slate-500">{a.channel}</span>
                {!a.is_read && <span className="w-2 h-2 rounded-full bg-blue-500" />}
              </div>
              <h3 className="text-white font-medium">{a.title}</h3>
              <p className="text-sm text-slate-400 mt-1 line-clamp-2">{a.message}</p>
              <p className="text-xs text-slate-500 mt-2">{new Date(a.created_at).toLocaleString()}</p>
            </div>
            <div className="flex gap-2 shrink-0">
              {!a.is_read && (
                <button onClick={() => markRead(a.id)} className="btn-secondary text-xs px-3 py-1.5" title="Mark read">
                  <Eye className="w-3.5 h-3.5" />
                </button>
              )}
              {a.status !== 'acknowledged' && a.status !== 'actioned' && (
                <button onClick={() => acknowledge(a.id)} className="btn-primary text-xs px-3 py-1.5" title="Acknowledge">
                  <Check className="w-3.5 h-3.5" />
                </button>
              )}
            </div>
          </div>
        ))}
      </div>

      {total > 20 && (
        <div className="flex justify-center gap-2">
          <button onClick={() => setPage(p => Math.max(1, p - 1))} className="btn-secondary text-sm" disabled={page === 1}>Previous</button>
          <span className="text-slate-400 py-2 px-4 text-sm">Page {page}</span>
          <button onClick={() => setPage(p => p + 1)} className="btn-secondary text-sm" disabled={alerts.length < 20}>Next</button>
        </div>
      )}
    </div>
  );
}
