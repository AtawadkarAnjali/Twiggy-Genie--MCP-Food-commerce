import React, { useEffect, useState } from 'react';
import { Save, MapPin, Plus, Trash2, Sparkles, CheckCircle2 } from 'lucide-react';
import { apiFetch } from '../api';
import { useAuth } from '../context/AuthContext';
import type { Address } from '../types';

const ALLERGEN_OPTIONS = ['dairy', 'egg', 'gluten', 'peanut', 'shellfish', 'soy', 'tree_nut'];
const CITIES = ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Pune', 'Chennai'];

export default function ProfilePage() {
  const { user, refreshProfile } = useAuth();
  const [name, setName] = useState('');
  const [diet, setDiet] = useState('veg');
  const [city, setCity] = useState('Bengaluru');
  const [budget, setBudget] = useState(500);
  const [allergens, setAllergens] = useState<string[]>([]);
  const [lang, setLang] = useState('en');
  const [addresses, setAddresses] = useState<Address[]>([]);

  const [newLabel, setNewLabel] = useState('Home');
  const [newStreet, setNewStreet] = useState('');
  const [newCity, setNewCity] = useState('Bengaluru');
  const [savedMsg, setSavedMsg] = useState('');

  useEffect(() => {
    if (!user) return;
    setName(user.name);
    setDiet(user.diet);
    setCity(user.city);
    setBudget(user.budget);
    setAllergens(user.allergens || []);
    setLang(user.preferred_language || 'en');
    setAddresses(user.addresses || []);
    setNewCity(user.city);
  }, [user]);

  if (!user) {
    return (
      <div className="mx-auto max-w-xl px-4 py-20 text-center text-slate-600">
        Please sign in to manage your profile and dietary guardrails.
      </div>
    );
  }

  const toggleAllergen = (a: string) =>
    setAllergens((prev) => (prev.includes(a) ? prev.filter((x) => x !== a) : [...prev, a]));

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch('/api/profile', {
      method: 'PUT',
      body: JSON.stringify({ name, diet, city, budget, allergens, preferred_language: lang }),
    });
    await refreshProfile();
    setSavedMsg('Profile & safety guardrails saved!');
    setTimeout(() => setSavedMsg(''), 2500);
  };

  const addAddress = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newStreet.trim()) return;
    await apiFetch('/api/profile/addresses', {
      method: 'POST',
      body: JSON.stringify({ label: newLabel, street: newStreet, city: newCity, is_default: true }),
    });
    setNewStreet('');
    await refreshProfile();
  };

  const deleteAddress = async (id: string) => {
    await apiFetch(`/api/profile/addresses/${id}`, { method: 'DELETE' });
    await refreshProfile();
  };

  const freqEntries = Object.entries(user.frequent_dishes || {}).sort((a, b) => b[1] - a[1]);

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      <div>
        <h1 className="font-display text-3xl font-extrabold text-slate-900">Profile & Preferences</h1>
        <p className="text-sm text-slate-600">
          Your dietary rules and allergens are strictly enforced across REST, MCP, and Genie AI.
        </p>
      </div>

      {savedMsg && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-semibold text-emerald-700">
          <CheckCircle2 className="h-4 w-4" /> {savedMsg}
        </div>
      )}

      <form onSubmit={saveProfile} className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-xs space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">Display Name</label>
            <input value={name} onChange={(e) => setName(e.target.value)} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">Default City</label>
            <select value={city} onChange={(e) => setCity(e.target.value)} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm">
              {CITIES.map((c) => <option key={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">Dietary Preference</label>
            <select value={diet} onChange={(e) => setDiet(e.target.value)} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm">
              <option value="veg">Vegetarian (veg)</option>
              <option value="jain">Jain (jain)</option>
              <option value="eggetarian">Eggetarian</option>
              <option value="nonveg">Non-Veg</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">Default Budget (₹)</label>
            <input type="number" min={50} value={budget} onChange={(e) => setBudget(Number(e.target.value))} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">Preferred Language (Bonus)</label>
            <select value={lang} onChange={(e) => setLang(e.target.value)} className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm">
              <option value="en">English</option>
              <option value="hinglish">Hinglish</option>
              <option value="hi">Hindi (हिन्दी)</option>
              <option value="mr">Marathi (मराठी)</option>
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-bold text-slate-700 mb-2">Allergen Exclusions</label>
          <div className="flex flex-wrap gap-2">
            {ALLERGEN_OPTIONS.map((a) => (
              <button
                type="button"
                key={a}
                onClick={() => toggleAllergen(a)}
                className={`rounded-full px-3.5 py-1.5 text-xs font-bold border transition ${
                  allergens.includes(a)
                    ? 'border-red-400 bg-red-50 text-red-700'
                    : 'border-slate-200 bg-slate-50 text-slate-600'
                }`}
              >
                {allergens.includes(a) ? `✕ ${a}` : a}
              </button>
            ))}
          </div>
        </div>

        <button type="submit" className="inline-flex items-center gap-2 rounded-full bg-[#FF5722] px-5 py-2.5 text-sm font-bold text-white hover:bg-[#E84312]">
          <Save className="h-4 w-4" /> Save Preferences
        </button>
      </form>

      {/* Saved Addresses */}
      <div className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-xs space-y-4">
        <h2 className="font-display text-lg font-bold text-slate-900 flex items-center gap-2">
          <MapPin className="h-5 w-5 text-[#FF5722]" /> Delivery Addresses
        </h2>
        <div className="space-y-2">
          {addresses.map((a) => (
            <div key={a.id} className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm">
              <div>
                <p className="font-bold text-slate-900">
                  {a.label} {a.is_default && <span className="ml-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] text-emerald-700">Default</span>}
                </p>
                <p className="text-xs text-slate-600">{a.street}, {a.city}</p>
              </div>
              <button onClick={() => deleteAddress(a.id)} className="text-slate-400 hover:text-red-600">
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))}
        </div>
        <form onSubmit={addAddress} className="grid gap-2 sm:grid-cols-12 pt-2">
          <input value={newLabel} onChange={(e) => setNewLabel(e.target.value)} placeholder="Label" className="sm:col-span-2 rounded-xl border border-slate-200 px-3 py-2 text-xs" />
          <input value={newStreet} onChange={(e) => setNewStreet(e.target.value)} placeholder="Street address" required className="sm:col-span-5 rounded-xl border border-slate-200 px-3 py-2 text-xs" />
          <select value={newCity} onChange={(e) => setNewCity(e.target.value)} className="sm:col-span-3 rounded-xl border border-slate-200 px-3 py-2 text-xs bg-white">
            {CITIES.map((c) => <option key={c}>{c}</option>)}
          </select>
          <button type="submit" className="sm:col-span-2 inline-flex items-center justify-center gap-1 rounded-xl bg-slate-900 px-3 py-2 text-xs font-bold text-white hover:bg-slate-800">
            <Plus className="h-3.5 w-3.5" /> Add
          </button>
        </form>
      </div>

      {/* Preference Memory (Bonus C) */}
      <div className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-xs space-y-3">
        <h2 className="font-display text-lg font-bold text-slate-900 flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-[#FF5722]" /> Genie Preference Memory
        </h2>
        <p className="text-xs text-slate-500">Learned automatically from your confirmed orders.</p>
        <div className="flex flex-wrap gap-2">
          {(user.preferred_cuisines || []).length > 0 ? (
            user.preferred_cuisines.map((c) => (
              <span key={c} className="rounded-full bg-orange-50 px-3 py-1 text-xs font-semibold text-[#E84312]">
                {c}
              </span>
            ))
          ) : (
            <span className="text-xs text-slate-400">No favorite cuisines recorded yet.</span>
          )}
        </div>
        {freqEntries.length > 0 && (
          <div className="pt-2 text-xs text-slate-600">
            Frequently ordered:{' '}
            {freqEntries.slice(0, 5).map(([dish, cnt]) => `${dish} (${cnt}x)`).join(', ')}
          </div>
        )}
      </div>
    </div>
  );
}
