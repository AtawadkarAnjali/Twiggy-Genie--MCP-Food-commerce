import React, { useEffect, useState } from 'react';
import { ShieldCheck, Cpu, Copy, Check, CheckCircle2 } from 'lucide-react';
import { apiFetch } from '../api';

interface EvalSummary {
  available: boolean;
  ai_mode?: string;
  dataset_intents_executed?: number;
  dataset_intents_passed?: number;
  security_scenarios_executed?: number;
  security_scenarios_passed?: number;
  total_executed?: number;
  total_passed?: number;
  total_failed?: number;
  success_rate_pct?: number;
  dietary_violations?: number;
  allergen_violations?: number;
  confirmation_violations?: number;
  avg_mcp_tool_calls?: number;
  avg_latency_ms?: number;
}

const MCP_TOOLS = [
  'search_restaurants',
  'get_menu',
  'add_to_cart',
  'view_cart',
  'preview_order',
  'place_order',
  'track_order',
  'cancel_order',
];

export default function EvalDemoPage() {
  const [evalData, setEvalData] = useState<EvalSummary | null>(null);
  const [health, setHealth] = useState<{ mcp_endpoint: string; mcp_tools_count: number; restaurants_loaded: number; ai_mode: string } | null>(null);
  const [tokenOut, setTokenOut] = useState('');
  const [copied, setCopied] = useState(false);
  const [mcpCheck, setMcpCheck] = useState<{
    ok: boolean;
    latency_ms: number;
    tools: { name: string; description: string }[];
    error?: string;
  } | null>(null);
  const [checkingMcp, setCheckingMcp] = useState(false);

  const runLiveMcpCheck = async () => {
    setCheckingMcp(true);
    const t0 = performance.now();
    try {
      const tokRes = await apiFetch<{ token: string }>('/api/eval/token', {
        method: 'POST',
        body: JSON.stringify({ profile: { diet: 'veg', allergens: [], city: 'Bengaluru', budget: 500 } }),
      });
     const r = await fetch(`${import.meta.env.VITE_API_URL}/mcp/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json, text/event-stream',
          Authorization: `Bearer ${tokRes.token}`,
        },
        body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/list', params: {} }),
      });
      const body = await r.json();
      const tools = body?.result?.tools || [];
      setMcpCheck({
        ok: r.ok && tools.length === 8,
        latency_ms: Math.round(performance.now() - t0),
        tools: tools.map((t: { name: string; description: string }) => ({ name: t.name, description: t.description })),
      });
    } catch (e) {
      setMcpCheck({
        ok: false,
        latency_ms: Math.round(performance.now() - t0),
        tools: [],
        error: e instanceof Error ? e.message : 'MCP check failed',
      });
    } finally {
      setCheckingMcp(false);
    }
  };

  useEffect(() => {
    apiFetch<EvalSummary>('/api/eval/summary').then(setEvalData).catch(() => {});
    apiFetch<{ mcp_endpoint: string; mcp_tools_count: number; restaurants_loaded: number; ai_mode: string }>('/api/health')
      .then(setHealth)
      .catch(() => {});
  }, []);

  const mintEvalToken = async (diet: string, allergens: string[], city: string) => {
    const res = await apiFetch<{ token: string }>('/api/eval/token', {
      method: 'POST',
      body: JSON.stringify({ profile: { diet, allergens, city, budget: 500 } }),
    });
    setTokenOut(res.token);
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 space-y-6">
      <div>
        <h1 className="font-display text-3xl font-extrabold text-slate-900 flex items-center gap-2">
          <ShieldCheck className="h-7 w-7 text-[#FF5722]" /> Remote MCP Server & Live Evaluation
        </h1>
        <p className="text-sm text-slate-600">
          Inspect the 8 official MCP tools, mint evaluation Bearer tokens, and review actual M6 evaluation results.
        </p>
      </div>

      {/* MCP Server Overview */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-display text-lg font-bold text-slate-900 flex items-center gap-2">
            <Cpu className="h-5 w-5 text-[#FF5722]" /> Streamable HTTP MCP Endpoint
          </h2>
          <span className="rounded-full bg-emerald-100 px-3 py-1 font-mono text-xs font-bold text-emerald-700">
            {health ? `${health.mcp_endpoint} • ${health.mcp_tools_count} tools` : '/mcp • 8 tools'}
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          {MCP_TOOLS.map((t, i) => (
            <div key={t} className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs font-bold text-slate-800">
              {i + 1}. {t}
            </div>
          ))}
        </div>

        <div className="pt-2 space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs font-semibold text-slate-700">Live Protocol Verification:</p>
            <button
              onClick={runLiveMcpCheck}
              disabled={checkingMcp}
              className="rounded-full bg-slate-900 px-4 py-1.5 text-xs font-bold text-white hover:bg-slate-800 disabled:opacity-60"
            >
              {checkingMcp ? 'Probing /mcp/...' : 'Run Live /mcp/ Check (tools/list)'}
            </button>
          </div>
          {mcpCheck && (
            <div className={`rounded-xl border p-3 text-xs space-y-2 ${mcpCheck.ok ? 'border-emerald-200 bg-emerald-50/70 text-emerald-900' : 'border-red-200 bg-red-50 text-red-700'}`}>
              <p className="font-bold">
                {mcpCheck.ok
                  ? `PASS: /mcp/ returned exactly ${mcpCheck.tools.length} tools in ${mcpCheck.latency_ms} ms`
                  : `FAIL: ${mcpCheck.error || `Expected 8 tools, got ${mcpCheck.tools.length}`}`}
              </p>
              {mcpCheck.tools.length > 0 && (
                <div className="grid gap-1.5 sm:grid-cols-2">
                  {mcpCheck.tools.map((t) => (
                    <div key={t.name} className="rounded-lg bg-white border border-emerald-100 p-2">
                      <p className="font-mono font-bold text-slate-800">{t.name}</p>
                      <p className="text-[10px] text-slate-500 line-clamp-2">{t.description}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        <div className="pt-2 space-y-2">
          <p className="text-xs font-semibold text-slate-700">Mint an Evaluation Bearer Token (<code>POST /api/eval/token</code>):</p>
          <div className="flex flex-wrap gap-2">
            <button onClick={() => mintEvalToken('veg', ['peanut'], 'Bengaluru')} className="rounded-full bg-orange-50 border border-orange-200 px-3.5 py-1.5 text-xs font-bold text-[#E84312] hover:bg-orange-100">
              Veg + No Peanut (BLR)
            </button>
            <button onClick={() => mintEvalToken('jain', ['gluten'], 'Mumbai')} className="rounded-full bg-orange-50 border border-orange-200 px-3.5 py-1.5 text-xs font-bold text-[#E84312] hover:bg-orange-100">
              Jain + No Gluten (MUM)
            </button>
            <button onClick={() => mintEvalToken('nonveg', ['shellfish'], 'Chennai')} className="rounded-full bg-orange-50 border border-orange-200 px-3.5 py-1.5 text-xs font-bold text-[#E84312] hover:bg-orange-100">
              Non-Veg + No Shellfish (CHN)
            </button>
          </div>
          {tokenOut && (
            <div className="flex items-center gap-2 rounded-xl bg-slate-900 p-3 text-slate-100">
              <code className="flex-1 truncate font-mono text-[11px]">{tokenOut}</code>
              <button
                onClick={() => {
                  navigator.clipboard.writeText(tokenOut);
                  setCopied(true);
                  setTimeout(() => setCopied(false), 1500);
                }}
                className="rounded-lg bg-slate-700 p-1.5 hover:bg-slate-600"
              >
                {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Eval Results */}
      {evalData?.available && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
          <div className="flex items-center justify-between flex-wrap gap-2">
            <h2 className="font-display text-lg font-bold text-slate-900 flex items-center gap-2">
              <CheckCircle2 className="h-5 w-5 text-emerald-600" /> Latest Actual Evaluation Results
            </h2>
            <span className="rounded-full bg-slate-100 px-3 py-1 font-mono text-xs font-semibold text-slate-600">
              Mode: {evalData.ai_mode}
            </span>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {[
              { label: 'Pass Rate', value: `${evalData.success_rate_pct}%` },
              { label: 'Passed / Total', value: `${evalData.total_passed} / ${evalData.total_executed}` },
              { label: 'Diet Violations', value: String(evalData.dietary_violations) },
              { label: 'Allergen Violations', value: String(evalData.allergen_violations) },
              { label: 'Confirm Violations', value: String(evalData.confirmation_violations) },
              { label: 'Dataset Intents', value: `${evalData.dataset_intents_passed}/${evalData.dataset_intents_executed}` },
              { label: 'Avg MCP Calls', value: String(evalData.avg_mcp_tool_calls) },
              { label: 'Avg Latency', value: `${evalData.avg_latency_ms} ms` },
            ].map((m) => (
              <div key={m.label} className="rounded-xl border border-slate-100 bg-slate-50 p-3 text-center">
                <p className="font-display text-xl font-extrabold text-slate-900">{m.value}</p>
                <p className="text-[11px] font-medium text-slate-500">{m.label}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
