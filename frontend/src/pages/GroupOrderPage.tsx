import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Users, Plus, Share2, ShoppingBag } from 'lucide-react';
import { apiFetch } from '../api';
import { useAuth } from '../context/AuthContext';
import type { Dish, GroupOrder, Restaurant } from '../types';

export default function GroupOrderPage() {
  const { user, refreshCart } = useAuth();
  const navigate = useNavigate();

  const [groups, setGroups] = useState<GroupOrder[]>([]);
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [selectedRest, setSelectedRest] = useState('R001');
  const [title, setTitle] = useState('Team Lunch Order');

  const [joinCode, setJoinCode] = useState('');
  const [activeGroup, setActiveGroup] = useState<GroupOrder | null>(null);
  const [groupMenu, setGroupMenu] = useState<Dish[]>([]);
  const [participant, setParticipant] = useState(user?.name || 'Guest');
  const [msg, setMsg] = useState('');

  useEffect(() => {
    apiFetch<{ restaurants: Restaurant[] }>('/api/restaurants?open_only=true&limit=25')
      .then((r) => setRestaurants(r.restaurants))
      .catch(() => {});
    if (user) {
      apiFetch<{ groups: GroupOrder[] }>('/api/groups')
        .then((r) => setGroups(r.groups))
        .catch(() => {});
    }
  }, [user]);

  const loadGroup = async (code: string) => {
    setMsg('');
    try {
      const g = await apiFetch<GroupOrder>(`/api/groups/${code.trim().toUpperCase()}`);
      setActiveGroup(g);
      if (g.restaurant) {
        const m = await apiFetch<{ dishes: Dish[] }>(`/api/restaurants/${g.restaurant.id}/menu`);
        setGroupMenu(m.dishes);
      }
    } catch (e) {
      setMsg(e instanceof Error ? e.message : 'Group not found');
    }
  };

  const createGroup = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      navigate('/login');
      return;
    }
    try {
      const g = await apiFetch<GroupOrder>('/api/groups', {
        method: 'POST',
        body: JSON.stringify({ restaurant_id: selectedRest, title }),
      });
      setGroups((prev) => [g, ...prev]);
      await loadGroup(g.share_code);
    } catch (e) {
      setMsg(e instanceof Error ? e.message : 'Could not create group');
    }
  };

  const addItem = async (dishId: string) => {
    if (!activeGroup) return;
    const g = await apiFetch<GroupOrder>(`/api/groups/${activeGroup.share_code}/items`, {
      method: 'POST',
      body: JSON.stringify({ participant_name: participant || 'Guest', dish_id: dishId, quantity: 1 }),
    });
    setActiveGroup(g);
  };

  const loadToCart = async () => {
    if (!activeGroup) return;
    try {
      const res = await apiFetch<{ skipped: { dish_id: string; reason: string }[] }>(
        `/api/groups/${activeGroup.share_code}/load-to-cart`,
        { method: 'POST' }
      );
      await refreshCart();
      if (res.skipped.length > 0) {
        setMsg(`Loaded safe items to cart. Skipped ${res.skipped.length} item(s) blocked by your profile guardrails.`);
      }
      navigate('/cart');
    } catch (e) {
      setMsg(e instanceof Error ? e.message : 'Could not load group to cart');
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 space-y-6">
      <div>
        <h1 className="font-display text-3xl font-extrabold text-slate-900 flex items-center gap-2">
          <Users className="h-7 w-7 text-[#FF5722]" /> Group Ordering (Bonus)
        </h1>
        <p className="text-sm text-slate-600">
          Create a shareable code so teammates can add dishes, then load the combined cart into normal confirmed checkout.
        </p>
      </div>

      {msg && <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs font-semibold text-amber-800">{msg}</div>}

      <div className="grid gap-6 md:grid-cols-2">
        <form onSubmit={createGroup} className="rounded-2xl border border-slate-200 bg-white p-5 space-y-3 shadow-xs">
          <h2 className="font-display text-base font-bold text-slate-900">Create a Group Order</h2>
          <input value={title} onChange={(e) => setTitle(e.target.value)} required className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" placeholder="Group title" />
          <select value={selectedRest} onChange={(e) => setSelectedRest(e.target.value)} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm bg-white">
            {restaurants.map((r) => (
              <option key={r.id} value={r.id}>{r.id} — {r.name} ({r.city})</option>
            ))}
          </select>
          <button type="submit" className="w-full rounded-full bg-[#FF5722] py-2.5 text-sm font-bold text-white hover:bg-[#E84312]">
            Create Shareable Group
          </button>
        </form>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 space-y-3 shadow-xs">
          <h2 className="font-display text-base font-bold text-slate-900">Join Existing Group</h2>
          <div className="flex gap-2">
            <input value={joinCode} onChange={(e) => setJoinCode(e.target.value)} placeholder="Enter 8-char code" className="flex-1 rounded-xl border border-slate-200 px-3 py-2 text-sm uppercase font-mono" />
            <button onClick={() => loadGroup(joinCode)} className="rounded-xl bg-slate-900 px-4 py-2 text-sm font-bold text-white">
              Load
            </button>
          </div>
          {groups.length > 0 && (
            <div className="pt-2 space-y-1">
              <p className="text-[11px] font-bold uppercase text-slate-400">Your Groups</p>
              {groups.map((g) => (
                <button key={g.id} onClick={() => loadGroup(g.share_code)} className="flex w-full items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-xs hover:bg-orange-50">
                  <span className="font-semibold text-slate-800">{g.title}</span>
                  <span className="font-mono font-bold text-[#E84312]">{g.share_code}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {activeGroup && (
        <div className="rounded-2xl border border-orange-200 bg-white p-6 space-y-4 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
            <div>
              <h3 className="font-display text-xl font-bold text-slate-900">{activeGroup.title}</h3>
              <p className="text-xs text-slate-600">{activeGroup.restaurant?.name} • {activeGroup.participant_count} participant(s)</p>
            </div>
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1 rounded-full bg-orange-50 border border-orange-200 px-3 py-1 font-mono text-xs font-bold text-[#E84312]">
                <Share2 className="h-3.5 w-3.5" /> Code: {activeGroup.share_code}
              </span>
              {user && activeGroup.owner_id === user.id && activeGroup.items.length > 0 && (
                <button onClick={loadToCart} className="inline-flex items-center gap-1.5 rounded-full bg-emerald-600 px-4 py-1.5 text-xs font-bold text-white hover:bg-emerald-700">
                  <ShoppingBag className="h-3.5 w-3.5" /> Load to Checkout (₹{activeGroup.subtotal.toFixed(0)})
                </button>
              )}
            </div>
          </div>

          {activeGroup.items.length > 0 && (
            <div className="space-y-1.5">
              {activeGroup.items.map((it) => (
                <div key={it.id} className="flex justify-between rounded-lg bg-slate-50 px-3 py-2 text-xs">
                  <span><strong>{it.participant_name}</strong> added {it.quantity}x {it.dish_name}</span>
                  <span className="font-bold">₹{it.line_total.toFixed(0)}</span>
                </div>
              ))}
            </div>
          )}

          <div className="flex items-center gap-2 pt-2">
            <label className="text-xs font-semibold text-slate-600">Your Name:</label>
            <input value={participant} onChange={(e) => setParticipant(e.target.value)} className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs" />
          </div>

          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {groupMenu.slice(0, 9).map((d) => (
              <div key={d.id} className="flex items-center justify-between rounded-xl border border-slate-200 p-3 text-xs">
                <div className="pr-2 min-w-0">
                  <p className="font-bold text-slate-900 truncate">{d.name}</p>
                  <p className="text-slate-500">₹{d.price.toFixed(0)} • {d.veg_type}</p>
                </div>
                <button onClick={() => addItem(d.id)} className="shrink-0 rounded-full bg-[#FF5722] p-1.5 text-white hover:bg-[#E84312]">
                  <Plus className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
