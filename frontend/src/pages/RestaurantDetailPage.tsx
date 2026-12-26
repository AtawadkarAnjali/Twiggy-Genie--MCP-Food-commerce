import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Star, Clock, MapPin, ShieldAlert, Loader2, ShoppingBag } from 'lucide-react';
import { apiFetch } from '../api';
import { useAuth } from '../context/AuthContext';
import type { Dish, Restaurant } from '../types';
import DishCard from '../components/DishCard';

export default function RestaurantDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user, addToCart, cart } = useAuth();
  const navigate = useNavigate();

  const [restaurant, setRestaurant] = useState<Restaurant | null>(null);
  const [dishes, setDishes] = useState<Dish[]>([]);
  const [query, setQuery] = useState('');
  const [onlySafe, setOnlySafe] = useState(false);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<{ type: 'ok' | 'err'; msg: string } | null>(null);

  useEffect(() => {
    if (!id) return;
    const params = new URLSearchParams();
    if (query.trim()) params.set('query', query.trim());
    if (onlySafe) params.set('only_safe', 'true');

    setLoading(true);
    apiFetch<{ restaurant: Restaurant; dishes: Dish[] }>(
      `/api/restaurants/${id}/menu?${params.toString()}`
    )
      .then((res) => {
        setRestaurant(res.restaurant);
        setDishes(res.dishes);
      })
      .catch((e) => setToast({ type: 'err', msg: e instanceof Error ? e.message : 'Failed to load menu' }))
      .finally(() => setLoading(false));
  }, [id, query, onlySafe, user?.diet]);

  const handleAdd = async (dish: Dish) => {
    if (!user) {
      navigate('/login');
      return;
    }
    try {
      await addToCart(dish.id, 1);
      setToast({ type: 'ok', msg: `Added ${dish.name} to cart!` });
      setTimeout(() => setToast(null), 2500);
    } catch (e) {
      setToast({ type: 'err', msg: e instanceof Error ? e.message : 'Could not add dish' });
    }
  };

  if (loading && !restaurant) {
    return (
      <div className="flex items-center justify-center py-24 text-slate-500 gap-2">
        <Loader2 className="h-5 w-5 animate-spin text-[#FF5722]" /> Loading menu...
      </div>
    );
  }

  if (!restaurant) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-16 text-center">
        <p className="text-lg font-bold text-slate-900">Restaurant not found.</p>
        <Link to="/discover" className="mt-4 inline-block text-sm font-bold text-[#E84312] hover:underline">
          Back to restaurants
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      <Link to="/discover" className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-600 hover:text-[#E84312]">
        <ArrowLeft className="h-4 w-4" /> All Restaurants
      </Link>

      {/* Header */}
      <div className="rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-mono text-xs font-bold text-slate-600">
                {restaurant.id}
              </span>
              <span
                className={`rounded-full px-2.5 py-0.5 text-xs font-bold uppercase ${
                  restaurant.is_open ? 'bg-emerald-100 text-emerald-700' : 'bg-red-100 text-red-700'
                }`}
              >
                {restaurant.is_open ? 'Open Now' : 'Closed — Ordering Disabled'}
              </span>
            </div>
            <h1 className="font-display text-3xl font-extrabold text-slate-900">{restaurant.name}</h1>
            <p className="text-sm text-slate-600">{restaurant.description}</p>
            <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500 pt-1">
              <span className="inline-flex items-center gap-1 font-bold text-emerald-700">
                <Star className="h-4 w-4 fill-emerald-600 text-emerald-600" /> {restaurant.rating.toFixed(1)}
              </span>
              <span>{restaurant.cuisine}</span>
              <span>{restaurant.open_hours}</span>
              <span className="inline-flex items-center gap-1">
                <MapPin className="h-3.5 w-3.5" /> {restaurant.city} ({restaurant.distance_km} km)
              </span>
              <span className="inline-flex items-center gap-1 font-semibold text-slate-700">
                <Clock className="h-3.5 w-3.5 text-[#FF5722]" /> {restaurant.eta_label}
              </span>
            </div>
          </div>

          {cart && cart.item_count > 0 && (
            <Link
              to="/cart"
              className="inline-flex items-center gap-2 rounded-full bg-[#FF5722] px-5 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-[#E84312]"
            >
              <ShoppingBag className="h-4 w-4" />
              View Cart ({cart.item_count}) • ₹{cart.total.toFixed(0)}
            </Link>
          )}
        </div>

        {restaurant.data_safety_warning && (
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2 text-xs text-amber-800">
            <ShieldAlert className="h-4 w-4 shrink-0" />
            <span>{restaurant.data_safety_warning}</span>
          </div>
        )}
      </div>

      {toast && (
        <div
          className={`rounded-xl px-4 py-3 text-sm font-semibold border ${
            toast.type === 'ok'
              ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
              : 'border-red-200 bg-red-50 text-red-700'
          }`}
        >
          {toast.msg}
        </div>
      )}

      {/* Menu Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search dishes in this menu..."
          className="w-full sm:w-80 rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm focus:border-[#FF5722] focus:outline-none"
        />
        <label className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 cursor-pointer">
          <input
            type="checkbox"
            checked={onlySafe}
            onChange={(e) => setOnlySafe(e.target.checked)}
            className="accent-[#FF5722]"
          />
          Show only safe dishes for my profile ({user?.diet || 'guest'})
        </label>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {dishes.map((d) => (
          <DishCard key={d.id} dish={d} onAdd={handleAdd} disabled={!restaurant.is_open} />
        ))}
      </div>
    </div>
  );
}
