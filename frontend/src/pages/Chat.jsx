import React, { useState, useRef, useEffect } from 'react';
import { MessageSquare, Send, Bot, User, Loader2 } from 'lucide-react';
import api from '../api/client';

export default function Chat() {
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Hello! I\'m your ComplianceIQ AI Assistant. Ask me anything about Indian regulatory compliance — SEBI, RBI, MCA, GST, IRDAI regulations, deadlines, or specific compliance requirements.', sources: [] }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEnd = useRef(null);

  useEffect(() => {
    messagesEnd.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || loading) return;

    const question = input.trim();
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: question }]);
    setLoading(true);

    try {
      const response = await api.askQuestion(question);
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: response.answer,
        sources: response.sources || [],
        confidence: response.confidence,
      }]);
    } catch (e) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'I apologize, but I encountered an error processing your question. Please try again or ensure the knowledge base has been indexed.',
        sources: [],
      }]);
    } finally {
      setLoading(false);
    }
  };

  const suggestions = [
    'What are the latest SEBI circulars for stock brokers?',
    'What compliance deadlines are coming up this month?',
    'Summarize the latest RBI notification for NBFCs',
    'What are the penalties for missing GST filing deadlines?',
  ];

  return (
    <div className="h-[calc(100vh-8rem)] flex flex-col animate-fade-in">
      <div className="flex items-center gap-2 mb-4">
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <MessageSquare className="w-6 h-6 text-blue-400" /> AI Compliance Assistant
        </h1>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto space-y-4 mb-4 pr-2">
        {messages.map((msg, i) => (
          <div key={i} className={`chat-message flex gap-3 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}>
            <div className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 ${msg.role === 'user' ? 'bg-blue-600' : 'bg-slate-700'}`}>
              {msg.role === 'user' ? <User className="w-4 h-4 text-white" /> : <Bot className="w-4 h-4 text-blue-400" />}
            </div>
            <div className={`max-w-[75%] rounded-xl p-4 ${msg.role === 'user' ? 'bg-blue-600/20 border border-blue-500/30' : 'card'}`}>
              <div className="text-sm text-slate-200 whitespace-pre-wrap">{msg.content}</div>
              {msg.sources && msg.sources.length > 0 && (
                <div className="mt-3 pt-3 border-t border-slate-700">
                  <p className="text-xs text-slate-500 mb-2">Sources:</p>
                  {msg.sources.map((s, j) => (
                    <div key={j} className="text-xs text-slate-400 flex items-center gap-2 mb-1">
                      <span className={`badge-${s.severity === 'critical' ? 'critical' : s.severity === 'important' ? 'important' : 'informational'}`}>{s.severity}</span>
                      <span>{s.title} ({s.regulator})</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div className="chat-message flex gap-3">
            <div className="w-8 h-8 rounded-lg bg-slate-700 flex items-center justify-center"><Bot className="w-4 h-4 text-blue-400" /></div>
            <div className="card flex items-center gap-2"><Loader2 className="w-4 h-4 animate-spin text-blue-400" /><span className="text-sm text-slate-400">Analyzing regulations...</span></div>
          </div>
        )}
        <div ref={messagesEnd} />
      </div>

      {/* Suggestions */}
      {messages.length <= 2 && (
        <div className="flex flex-wrap gap-2 mb-3">
          {suggestions.map((s, i) => (
            <button key={i} onClick={() => { setInput(s); }} className="text-xs bg-slate-800 border border-slate-700 text-slate-300 px-3 py-1.5 rounded-lg hover:bg-slate-700 transition-colors">{s}</button>
          ))}
        </div>
      )}

      {/* Input */}
      <div className="flex gap-3">
        <input
          value={input} onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && handleSend()}
          className="input-field flex-1" placeholder="Ask about compliance regulations..."
          disabled={loading}
        />
        <button onClick={handleSend} disabled={loading || !input.trim()} className="btn-primary px-6">
          <Send className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}
