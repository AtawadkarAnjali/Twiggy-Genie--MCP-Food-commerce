import React, { useState } from 'react';
import { Terminal, CheckCircle2, ShieldAlert, XCircle, ChevronDown, ChevronUp } from 'lucide-react';
import type { ToolTraceItem } from '../types';

export default function ToolTrace({ trace }: { trace: ToolTraceItem[] }) {
  const [open, setOpen] = useState(false);
  if (!trace || trace.length === 0) return null;

  return (
    <div className="mt-2 rounded-xl border border-slate-200/90 bg-slate-50/90 text-xs overflow-hidden">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between px-3 py-2 text-left font-medium text-slate-700 hover:bg-slate-100/80 transition"
      >
        <span className="inline-flex items-center gap-1.5">
          <Terminal className="h-3.5 w-3.5 text-[#FF5722]" />
          MCP Tool Trace ({trace.length} call{trace.length > 1 ? 's' : ''})
        </span>
        {open ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
      </button>

      {open && (
        <div className="divide-y divide-slate-200/70 border-t border-slate-200/70">
          {trace.map((t, i) => (
            <div key={i} className="px-3 py-2 space-y-1 bg-white/70">
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 font-mono font-bold text-slate-800">
                  {t.status === 'ok' && <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />}
                  {t.status === 'blocked' && <ShieldAlert className="h-3.5 w-3.5 text-amber-600" />}
                  {t.status === 'error' && <XCircle className="h-3.5 w-3.5 text-red-600" />}
                  {t.tool}
                </span>
                <span className="font-mono text-[10px] text-slate-400">{t.latency_ms} ms</span>
              </div>
              <p className="text-slate-600">{t.result_summary}</p>
              <pre className="overflow-x-auto rounded-lg bg-slate-900 p-2 font-mono text-[10px] text-slate-200">
                {JSON.stringify(t.arguments, null, 2)}
              </pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
