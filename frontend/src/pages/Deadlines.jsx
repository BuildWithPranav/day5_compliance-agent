import React, { useState, useEffect } from 'react';
import { Calendar, CheckCircle, Clock, AlertTriangle } from 'lucide-react';
import api from '../api/client';

const statusColors = {
  upcoming: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
  due_soon: 'bg-amber-500/20 text-amber-400 border-amber-500/30',
  overdue: 'bg-red-500/20 text-red-400 border-red-500/30',
  completed: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
};

export default function Deadlines() {
  const [deadlines, setDeadlines] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => { loadDeadlines(); }, []);

  const loadDeadlines = async () => {
    setLoading(true);
    try {
      const data = await api.getDeadlines({ page: 1, page_size: 50 });
      setDeadlines(data?.deadlines || []);
      setTotal(data?.total || 0);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  };

  const markComplete = async (id) => {
    await api.updateDeadline(id, { is_completed: true, completion_notes: 'Completed via dashboard' });
    loadDeadlines();
  };

  const formatDate = (d) => new Date(d).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
  const daysUntil = (d) => Math.ceil((new Date(d) - new Date()) / (1000*60*60*24));

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2"><Calendar className="w-6 h-6 text-blue-400" /> Deadlines</h1>
          <p className="text-slate-400 text-sm mt-1">{total} total compliance deadlines</p>
        </div>
      </div>

      {loading ? (
        <div className="text-center py-12 text-slate-400 animate-pulse">Loading deadlines...</div>
      ) : (
        <div className="space-y-3">
          {deadlines.map(d => {
            const days = daysUntil(d.due_date);
            return (
              <div key={d.id} className="card flex items-center gap-4">
                <div className={`w-16 text-center shrink-0 ${d.is_completed ? 'text-emerald-400' : days < 0 ? 'text-red-400' : days <= 7 ? 'text-amber-400' : 'text-blue-400'}`}>
                  <div className="text-2xl font-bold">{days < 0 ? Math.abs(days) : days}</div>
                  <div className="text-[10px] uppercase tracking-wider">{days < 0 ? 'overdue' : 'days left'}</div>
                </div>
                <div className="flex-1 min-w-0">
                  <h3 className="text-white font-medium truncate">{d.title}</h3>
                  <p className="text-sm text-slate-400 mt-0.5">Due: {formatDate(d.due_date)}</p>
                </div>
                <span className={`text-xs font-semibold px-2.5 py-0.5 rounded-full border ${statusColors[d.status] || 'border-slate-600 text-slate-400'}`}>
                  {d.status.replace('_', ' ')}
                </span>
                {!d.is_completed && (
                  <button onClick={() => markComplete(d.id)} className="btn-primary text-xs px-3 py-1.5 flex items-center gap-1">
                    <CheckCircle className="w-3.5 h-3.5" /> Complete
                  </button>
                )}
              </div>
            );
          })}
          {deadlines.length === 0 && <div className="card text-center py-12 text-slate-500">No deadlines found</div>}
        </div>
      )}
    </div>
  );
}
