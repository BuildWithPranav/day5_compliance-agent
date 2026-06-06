import React, { useState, useEffect } from 'react';
import { Shield, AlertTriangle, Clock, Users, FileText, TrendingUp, Activity, Bell } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import api from '../api/client';

const COLORS = { critical: '#ef4444', important: '#f59e0b', informational: '#3b82f6' };

function StatCard({ icon: Icon, label, value, color, sub }) {
  return (
    <div className="card flex items-start gap-4">
      <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${color}`}>
        <Icon className="w-5 h-5 text-white" />
      </div>
      <div>
        <p className="text-sm text-slate-400">{label}</p>
        <p className="text-2xl font-bold text-white">{value}</p>
        {sub && <p className="text-xs text-slate-500 mt-0.5">{sub}</p>}
      </div>
    </div>
  );
}

function ScoreRing({ score }) {
  const radius = 60;
  const circ = 2 * Math.PI * radius;
  const offset = circ - (score / 100) * circ;
  const color = score >= 80 ? '#10b981' : score >= 60 ? '#f59e0b' : '#ef4444';

  return (
    <div className="flex flex-col items-center">
      <svg width="150" height="150" viewBox="0 0 150 150">
        <circle cx="75" cy="75" r={radius} fill="none" stroke="#334155" strokeWidth="10" />
        <circle cx="75" cy="75" r={radius} fill="none" stroke={color} strokeWidth="10"
          strokeDasharray={circ} strokeDashoffset={offset} strokeLinecap="round"
          transform="rotate(-90 75 75)" className="score-ring" />
        <text x="75" y="70" textAnchor="middle" fill="white" fontSize="28" fontWeight="bold">{Math.round(score)}</text>
        <text x="75" y="92" textAnchor="middle" fill="#94a3b8" fontSize="12">/ 100</text>
      </svg>
      <p className="text-sm text-slate-400 mt-1">Avg Compliance Score</p>
    </div>
  );
}

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [heatmap, setHeatmap] = useState([]);
  const [updates, setUpdates] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [s, h, u] = await Promise.all([
        api.getDashboardStats(),
        api.getRiskHeatmap(),
        api.getRecentUpdates(8),
      ]);
      setStats(s);
      setHeatmap(h || []);
      setUpdates(u || []);
    } catch (e) {
      console.error('Dashboard load error:', e);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-slate-400 animate-pulse">Loading dashboard...</div>
      </div>
    );
  }

  const chartData = heatmap.map(h => ({
    name: h.regulator,
    critical: h.critical,
    important: h.important,
    informational: h.informational,
  }));

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Dashboard</h1>
          <p className="text-slate-400 text-sm mt-1">Real-time compliance monitoring overview</p>
        </div>
        <button onClick={loadData} className="btn-secondary text-sm">↻ Refresh</button>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard icon={Users} label="Active Clients" value={stats?.total_clients || 0} color="bg-blue-600" />
        <StatCard icon={FileText} label="Documents Indexed" value={stats?.total_documents || 0} color="bg-indigo-600" sub={`${stats?.documents_last_7_days || 0} in last 7 days`} />
        <StatCard icon={AlertTriangle} label="Pending Alerts" value={stats?.pending_alerts || 0} color="bg-amber-600" sub={`${stats?.critical_alerts || 0} critical`} />
        <StatCard icon={Clock} label="Overdue Deadlines" value={stats?.overdue_deadlines || 0} color="bg-red-600" sub={`${stats?.upcoming_deadlines || 0} upcoming`} />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Risk Heatmap */}
        <div className="card lg:col-span-2">
          <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <Activity className="w-5 h-5 text-blue-400" /> Risk Heatmap by Regulator
          </h3>
          <div className="h-64">
            {chartData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} />
                  <YAxis stroke="#94a3b8" fontSize={12} />
                  <Tooltip contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8 }} />
                  <Bar dataKey="critical" stackId="a" fill="#ef4444" radius={[0,0,0,0]} />
                  <Bar dataKey="important" stackId="a" fill="#f59e0b" />
                  <Bar dataKey="informational" stackId="a" fill="#3b82f6" radius={[4,4,0,0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-full text-slate-500">No heatmap data available</div>
            )}
          </div>
        </div>

        {/* Compliance Score */}
        <div className="card flex flex-col items-center justify-center">
          <ScoreRing score={stats?.avg_compliance_score || 100} />
        </div>
      </div>

      {/* Recent Updates */}
      <div className="card">
        <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
          <TrendingUp className="w-5 h-5 text-emerald-400" /> Latest Regulatory Updates
        </h3>
        <div className="space-y-3">
          {updates.length > 0 ? updates.map((u, i) => (
            <div key={i} className="flex items-start gap-3 p-3 bg-slate-900/50 rounded-lg border border-slate-700/50">
              <span className={`badge-${u.severity} shrink-0 mt-0.5`}>{u.severity}</span>
              <div className="min-w-0 flex-1">
                <p className="text-sm text-white font-medium truncate">{u.title}</p>
                <p className="text-xs text-slate-500 mt-0.5">{u.regulator} • {u.summary}</p>
              </div>
              {u.deadline && (
                <span className="text-xs text-red-400 shrink-0">📅 {new Date(u.deadline).toLocaleDateString()}</span>
              )}
            </div>
          )) : (
            <div className="text-center text-slate-500 py-8">No recent updates. Run a crawl to fetch regulations.</div>
          )}
        </div>
      </div>
    </div>
  );
}
