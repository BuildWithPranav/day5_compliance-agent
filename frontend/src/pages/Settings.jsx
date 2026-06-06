import React, { useState } from 'react';
import { Settings as SettingsIcon, Globe, Zap } from 'lucide-react';
import api from '../api/client';

const regulators = ['SEBI', 'RBI', 'MCA', 'GST', 'IRDAI', 'DGFT', 'FEMA', 'CBDT', 'CBIC'];

export default function Settings() {
  const [crawlResults, setCrawlResults] = useState(null);
  const [crawling, setCrawling] = useState(false);

  const runCrawl = async (codes = null) => {
    setCrawling(true);
    setCrawlResults(null);
    try {
      const results = await api.runCrawl(codes, true);
      setCrawlResults(results);
    } catch (e) {
      setCrawlResults([{ regulator: 'error', status: 'failed', errors: [e.message], documents_found: 0, new_documents: 0, updated_documents: 0, duration_seconds: 0 }]);
    } finally {
      setCrawling(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <h1 className="text-2xl font-bold text-white flex items-center gap-2"><SettingsIcon className="w-6 h-6 text-blue-400" /> Settings</h1>

      {/* Crawler Controls */}
      <div className="card">
        <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2"><Globe className="w-5 h-5 text-emerald-400" /> Regulator Crawler</h2>
        <p className="text-sm text-slate-400 mb-4">Manually trigger crawls for specific regulators or all at once.</p>
        <div className="flex flex-wrap gap-2 mb-4">
          {regulators.map(r => (
            <button key={r} onClick={() => runCrawl([r])} disabled={crawling}
              className="text-xs bg-slate-700 border border-slate-600 text-slate-300 px-3 py-1.5 rounded-lg hover:bg-slate-600 transition-colors disabled:opacity-50">
              {r}
            </button>
          ))}
        </div>
        <button onClick={() => runCrawl()} disabled={crawling} className="btn-primary flex items-center gap-2">
          <Zap className="w-4 h-4" /> {crawling ? 'Crawling...' : 'Crawl All Regulators'}
        </button>

        {crawlResults && (
          <div className="mt-4 space-y-2">
            {crawlResults.map((r, i) => (
              <div key={i} className={`p-3 rounded-lg border ${r.status === 'completed' ? 'bg-emerald-500/10 border-emerald-500/30' : r.status === 'failed' ? 'bg-red-500/10 border-red-500/30' : 'bg-slate-800 border-slate-700'}`}>
                <div className="flex justify-between items-center">
                  <span className="font-medium text-white">{r.regulator}</span>
                  <span className={`text-xs px-2 py-0.5 rounded-full ${r.status === 'completed' ? 'bg-emerald-500/20 text-emerald-400' : 'bg-red-500/20 text-red-400'}`}>{r.status}</span>
                </div>
                {r.status === 'completed' && (
                  <div className="text-xs text-slate-400 mt-1">{r.new_documents} new • {r.updated_documents} updated • {r.duration_seconds?.toFixed(1)}s</div>
                )}
                {r.errors?.length > 0 && <div className="text-xs text-red-400 mt-1">{r.errors.join(', ')}</div>}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* System Info */}
      <div className="card">
        <h2 className="text-lg font-semibold text-white mb-4">System Information</h2>
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div><span className="text-slate-400">Version</span><p className="text-white font-medium">1.0.0</p></div>
          <div><span className="text-slate-400">Crawl Frequency</span><p className="text-white font-medium">Every 6 hours</p></div>
          <div><span className="text-slate-400">LLM Engine</span><p className="text-white font-medium">Claude Sonnet</p></div>
          <div><span className="text-slate-400">Vector DB</span><p className="text-white font-medium">ChromaDB</p></div>
          <div><span className="text-slate-400">Embeddings</span><p className="text-white font-medium">OpenAI text-embedding-3-small</p></div>
          <div><span className="text-slate-400">Notification Channels</span><p className="text-white font-medium">WhatsApp, Email, Telegram</p></div>
        </div>
      </div>
    </div>
  );
}
