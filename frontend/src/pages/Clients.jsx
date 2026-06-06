import React, { useState, useEffect } from 'react';
import { Users, Plus, Search } from 'lucide-react';
import api from '../api/client';

export default function Clients() {
  const [clients, setClients] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({ name: '', email: '', phone: '', whatsapp_number: '', industry: 'NBFC', tier: 'starter' });

  useEffect(() => { loadClients(); }, []);

  const loadClients = async () => {
    setLoading(true);
    try {
      const params = { page: 1, page_size: 100 };
      if (search) params.search = search;
      const data = await api.getClients(params);
      setClients(data?.clients || []);
      setTotal(data?.total || 0);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  };

  const handleAdd = async (e) => {
    e.preventDefault();
    await api.createClient(form);
    setShowAdd(false);
    setForm({ name: '', email: '', phone: '', whatsapp_number: '', industry: 'NBFC', tier: 'starter' });
    loadClients();
  };

  const scoreColor = (s) => s >= 80 ? 'text-emerald-400' : s >= 60 ? 'text-amber-400' : 'text-red-400';

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2"><Users className="w-6 h-6 text-blue-400" /> Clients</h1>
          <p className="text-slate-400 text-sm mt-1">{total} active clients</p>
        </div>
        <button onClick={() => setShowAdd(true)} className="btn-primary text-sm flex items-center gap-2">
          <Plus className="w-4 h-4" /> Add Client
        </button>
      </div>

      <div className="flex gap-3">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
          <input value={search} onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadClients()}
            className="input-field w-full pl-10" placeholder="Search clients..." />
        </div>
        <button onClick={loadClients} className="btn-secondary text-sm">Search</button>
      </div>

      {showAdd && (
        <div className="card border-blue-500/30">
          <h3 className="text-lg font-semibold text-white mb-4">Add New Client</h3>
          <form onSubmit={handleAdd} className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <input required placeholder="Company Name" className="input-field" value={form.name} onChange={e => setForm({...form, name: e.target.value})} />
            <input required type="email" placeholder="Email" className="input-field" value={form.email} onChange={e => setForm({...form, email: e.target.value})} />
            <input placeholder="Phone" className="input-field" value={form.phone} onChange={e => setForm({...form, phone: e.target.value})} />
            <input placeholder="WhatsApp Number" className="input-field" value={form.whatsapp_number} onChange={e => setForm({...form, whatsapp_number: e.target.value})} />
            <select className="input-field" value={form.industry} onChange={e => setForm({...form, industry: e.target.value})}>
              {['NBFC','Stock Brokers','Listed Companies','Insurance Companies','Pharmaceutical Exporters','Manufacturing'].map(i => <option key={i} value={i}>{i}</option>)}
            </select>
            <select className="input-field" value={form.tier} onChange={e => setForm({...form, tier: e.target.value})}>
              {['starter','professional','enterprise'].map(t => <option key={t} value={t}>{t.charAt(0).toUpperCase()+t.slice(1)}</option>)}
            </select>
            <div className="col-span-2 flex gap-3">
              <button type="submit" className="btn-primary">Create Client</button>
              <button type="button" onClick={() => setShowAdd(false)} className="btn-secondary">Cancel</button>
            </div>
          </form>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {loading ? (
          <div className="col-span-full text-center py-12 text-slate-400 animate-pulse">Loading clients...</div>
        ) : clients.map(c => (
          <div key={c.id} className="card hover:border-slate-600 transition-colors">
            <div className="flex items-start justify-between mb-3">
              <div>
                <h3 className="text-white font-semibold">{c.name}</h3>
                <p className="text-xs text-slate-500">{c.email}</p>
              </div>
              <span className={`text-lg font-bold ${scoreColor(c.compliance_score)}`}>{Math.round(c.compliance_score)}</span>
            </div>
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-400">{c.industry}</span>
              <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold uppercase tracking-wider ${c.tier === 'enterprise' ? 'bg-purple-500/20 text-purple-400' : c.tier === 'professional' ? 'bg-blue-500/20 text-blue-400' : 'bg-slate-600/30 text-slate-400'}`}>
                {c.tier}
              </span>
            </div>
            {!c.is_active && <div className="mt-2 text-xs text-red-400">Inactive</div>}
          </div>
        ))}
      </div>
    </div>
  );
}
