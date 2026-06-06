import React, { useState, useEffect } from 'react';
import { FileText, Search, Play } from 'lucide-react';
import api from '../api/client';

export default function Documents() {
  const [docs, setDocs] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);

  useEffect(() => { loadDocs(); }, [page]);

  const loadDocs = async () => {
    setLoading(true);
    try {
      const params = { page, page_size: 20 };
      if (search) params.search = search;
      const data = await api.getDocuments(params);
      setDocs(data?.documents || []);
      setTotal(data?.total || 0);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  };

  const triggerProcess = async () => {
    await api.triggerProcessing();
    loadDocs();
  };

  const formatDate = (d) => d ? new Date(d).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : 'N/A';

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2"><FileText className="w-6 h-6 text-blue-400" /> Documents</h1>
          <p className="text-slate-400 text-sm mt-1">{total} regulatory documents indexed</p>
        </div>
        <button onClick={triggerProcess} className="btn-primary text-sm flex items-center gap-2">
          <Play className="w-4 h-4" /> Process Pending
        </button>
      </div>

      <div className="flex gap-3">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
          <input value={search} onChange={e => setSearch(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && loadDocs()}
            className="input-field w-full pl-10" placeholder="Search documents..." />
        </div>
        <button onClick={loadDocs} className="btn-secondary text-sm">Search</button>
      </div>

      <div className="card overflow-hidden p-0">
        <table className="w-full">
          <thead>
            <tr className="border-b border-slate-700">
              <th className="text-left px-4 py-3 text-xs font-semibold text-slate-400 uppercase">Title</th>
              <th className="text-left px-4 py-3 text-xs font-semibold text-slate-400 uppercase">Regulator</th>
              <th className="text-left px-4 py-3 text-xs font-semibold text-slate-400 uppercase">Severity</th>
              <th className="text-left px-4 py-3 text-xs font-semibold text-slate-400 uppercase">Deadline</th>
              <th className="text-left px-4 py-3 text-xs font-semibold text-slate-400 uppercase">Status</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan="5" className="text-center py-12 text-slate-400 animate-pulse">Loading...</td></tr>
            ) : docs.map(d => (
              <tr key={d.id} className="border-b border-slate-800 hover:bg-slate-800/50 transition-colors">
                <td className="px-4 py-3">
                  <p className="text-sm text-white font-medium truncate max-w-md">{d.title}</p>
                  <p className="text-xs text-slate-500 truncate max-w-md mt-0.5">{d.summary?.slice(0, 100)}</p>
                </td>
                <td className="px-4 py-3 text-sm text-slate-400">{d.document_type || 'Circular'}</td>
                <td className="px-4 py-3">
                  <span className={`badge-${d.severity}`}>{d.severity || 'N/A'}</span>
                </td>
                <td className="px-4 py-3 text-sm text-slate-400">{formatDate(d.deadline)}</td>
                <td className="px-4 py-3">
                  <span className={`text-xs px-2 py-0.5 rounded-full ${d.status === 'processed' ? 'bg-emerald-500/20 text-emerald-400' : d.status === 'processing' ? 'bg-amber-500/20 text-amber-400' : 'bg-slate-600/30 text-slate-400'}`}>
                    {d.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {docs.length === 0 && !loading && (
          <div className="text-center py-12 text-slate-500">No documents found</div>
        )}
      </div>

      {total > 20 && (
        <div className="flex justify-center gap-2">
          <button onClick={() => setPage(p => Math.max(1, p - 1))} className="btn-secondary text-sm" disabled={page === 1}>Previous</button>
          <span className="text-slate-400 py-2 px-4 text-sm">Page {page}</span>
          <button onClick={() => setPage(p => p + 1)} className="btn-secondary text-sm" disabled={docs.length < 20}>Next</button>
        </div>
      )}
    </div>
  );
}
