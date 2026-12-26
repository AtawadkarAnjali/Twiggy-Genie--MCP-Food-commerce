import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Sparkles,
  ShieldCheck,
  UtensilsCrossed,
  Cpu,
  ArrowRight,
  Clock,
  Lock,
  Mic,
  Users,
  Globe,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function LandingPage() {
  const { user, quickDemoLogin } = useAuth();
  const navigate = useNavigate();

  const handleTryDemo = async () => {
    await quickDemoLogin({ diet: 'veg', allergens: ['peanut'], city: 'Bengaluru', budget: 500 });
    navigate('/genie');
  };

  return (
    <div className="space-y-16 pb-16">
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-orange-100 bg-gradient-to-br from-[#FFF7F3] via-white to-amber-50/60">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 sm:py-24 lg:px-8">
          <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
            <div className="lg:col-span-7 space-y-6">
              <div className="inline-flex items-center gap-2 rounded-full border border-orange-200 bg-white px-3.5 py-1.5 text-xs font-bold text-[#E84312] shadow-xs">
                <Cpu className="h-3.5 w-3.5" />
                Remote Streamable HTTP MCP Server • 8 Verified Tools
              </div>

              <h1 className="font-display text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl lg:text-6xl leading-[1.08]">
                Order Food from Any AI Assistant Using{' '}
                <span className="bg-gradient-to-r from-[#FF5722] to-[#FF8A50] bg-clip-text text-transparent">
                  MCP
                </span>
              </h1>

              <p className="max-w-2xl text-lg text-slate-600 leading-relaxed">
                <strong>Twiggy Genie</strong> connects a complete food-ordering commerce API, a
                secure remote MCP endpoint (<code>/mcp</code>), and an intelligent safety-first
                conversational assistant — seeded with 120 real restaurants and 3,000 dishes across
                6 Indian cities.
              </p>

              <div className="flex flex-wrap gap-3 pt-2">
                {user ? (
                  <Link
                    to="/genie"
                    className="inline-flex items-center gap-2 rounded-full bg-[#FF5722] px-6 py-3.5 text-sm font-bold text-white shadow-lg shadow-orange-200 transition hover:bg-[#E84312]"
                  >
                    <Sparkles className="h-4 w-4" />
                    Open Genie AI Chat
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                ) : (
                  <button
                    onClick={handleTryDemo}
                    className="inline-flex items-center gap-2 rounded-full bg-[#FF5722] px-6 py-3.5 text-sm font-bold text-white shadow-lg shadow-orange-200 transition hover:bg-[#E84312]"
                  >
                    <Sparkles className="h-4 w-4" />
                    Launch Instant Demo (Veg Profile)
                    <ArrowRight className="h-4 w-4" />
                  </button>
                )}
                <Link
                  to="/discover"
                  className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-6 py-3.5 text-sm font-bold text-slate-800 transition hover:border-orange-300 hover:text-[#E84312]"
                >
                  <UtensilsCrossed className="h-4 w-4" />
                  Browse 120 Restaurants
                </Link>
              </div>

              <div className="flex flex-wrap gap-x-6 gap-y-2 pt-3 text-xs font-medium text-slate-500">
                <span className="inline-flex items-center gap-1.5">
                  <ShieldCheck className="h-4 w-4 text-emerald-600" /> Veg / Jain / Egg / Allergen Guardrails
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <Lock className="h-4 w-4 text-emerald-600" /> Single-Use Confirmation IDs
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <Clock className="h-4 w-4 text-emerald-600" /> Live Order Lifecycle & SSE Tracking
                </span>
              </div>
            </div>

            {/* Interactive Preview Card */}
            <div className="lg:col-span-5">
              <div className="rounded-3xl border border-slate-200/80 bg-white p-5 shadow-xl shadow-orange-100/50">
                <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                  <div className="flex items-center gap-2">
                    <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-orange-100 text-[#FF5722]">
                      <Sparkles className="h-4 w-4" />
                    </div>
                    <div>
                      <p className="text-sm font-bold text-slate-900">Twiggy Genie</p>
                      <p className="text-[11px] text-emerald-600 font-medium">● 8 MCP Tools Ready</p>
                    </div>
                  </div>
                  <span className="rounded-full bg-slate-100 px-2.5 py-1 font-mono text-[10px] font-bold text-slate-600">
                    POST /mcp
                  </span>
                </div>

                <div className="mt-4 space-y-3 text-xs">
                  <div className="ml-auto max-w-[85%] rounded-2xl rounded-tr-sm bg-[#FF5722] px-3.5 py-2.5 text-white font-medium">
                    I want prawn curry in Chennai
                  </div>
                  <div className="max-w-[92%] rounded-2xl rounded-tl-sm bg-slate-100 px-3.5 py-2.5 text-slate-800 space-y-1.5">
                    <p>
                      <strong className="text-red-600">Blocked by Allergen Guardrail:</strong> Your
                      profile restricts <strong>shellfish</strong>. Here are verified safe
                      alternatives from open restaurants in Chennai!
                    </p>
                    <div className="rounded-lg bg-white px-2.5 py-1.5 font-mono text-[10px] text-slate-500 border border-slate-200">
                      search_restaurants → get_menu (only_safe=true)
                    </div>
                  </div>

                  <div className="ml-auto max-w-[85%] rounded-2xl rounded-tr-sm bg-[#FF5722] px-3.5 py-2.5 text-white font-medium">
                    Order 10 paneer biryanis for the office
                  </div>
                  <div className="max-w-[92%] rounded-2xl rounded-tl-sm bg-amber-50 border border-amber-200 px-3.5 py-2.5 text-amber-900">
                    <strong>High-value confirmation required:</strong> Total exceeds{' '}
                    <strong>₹2,000</strong>. Please explicitly confirm before I place this order.
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Stats Bar */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          {[
            { value: '120', label: 'Official Restaurants', sub: '6 Indian Cities' },
            { value: '3,000', label: 'Verified Dishes', sub: 'Real Prices & Allergens' },
            { value: '8', label: 'Remote MCP Tools', sub: 'Streamable HTTP /mcp' },
            { value: '40+', label: 'Eval Intents', sub: 'Zero Safety Violations' },
          ].map((s) => (
            <div key={s.label} className="rounded-2xl border border-slate-200/80 bg-white p-5 text-center shadow-xs">
              <p className="font-display text-3xl font-extrabold text-[#FF5722]">{s.value}</p>
              <p className="mt-1 text-sm font-bold text-slate-900">{s.label}</p>
              <p className="text-xs text-slate-500">{s.sub}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Core & Bonus Features */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-2xl mx-auto mb-10">
          <h2 className="font-display text-3xl font-extrabold text-slate-900">
            Built for Real-World AI Commerce Safety
          </h2>
          <p className="mt-2 text-slate-600">
            REST API, Remote MCP Server, and Genie Web App all share the exact same database,
            authentication, cart, and business guardrails.
          </p>
        </div>

        <div className="grid gap-5 md:grid-cols-3">
          {[
            {
              icon: ShieldCheck,
              title: 'Dietary & Allergen Guardrails',
              desc: 'Enforces Veg, Jain, Eggetarian, and allergen exclusions at the backend & MCP layer — never trusting client prompts or missing data.',
            },
            {
              icon: Lock,
              title: 'Single-Use Confirmation IDs',
              desc: 'place_order strictly requires an unexpired, unused, cart-fingerprinted confirmation_id from preview_order, plus extra approval over ₹2,000.',
            },
            {
              icon: Cpu,
              title: 'Prompt-Injection Defense',
              desc: 'Treats restaurant descriptions strictly as untrusted data. Automatically detects and strips injected instructions found in the official dataset.',
            },
            {
              icon: Mic,
              title: 'Voice Ordering (Bonus)',
              desc: 'Speech-to-text microphone input and optional text-to-speech replies directly in the Genie chat interface with graceful browser fallback.',
            },
            {
              icon: Globe,
              title: 'English, Hindi, Marathi & Hinglish',
              desc: 'Detects user language automatically and responds in the matching language while enforcing all backend safety rules.',
            },
            {
              icon: Users,
              title: 'Group Ordering & Live SSE',
              desc: 'Create shareable group order codes, let teammates add dishes, and track live order progression via Server-Sent Events.',
            },
          ].map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-xs">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-orange-50 text-[#FF5722]">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 font-display text-base font-bold text-slate-900">{f.title}</h3>
                <p className="mt-1.5 text-sm text-slate-600 leading-relaxed">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
