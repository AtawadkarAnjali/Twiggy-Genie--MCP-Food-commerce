import React from 'react';
import { Link } from 'react-router-dom';
import { Star, Clock, MapPin, ShieldAlert } from 'lucide-react';
import type { Restaurant } from '../types';

const CUISINE_GRADIENTS: Record<string, string> = {
  'South Indian': 'from-amber-100 via-orange-50 to-yellow-100',
  'North Indian': 'from-orange-100 via-red-50 to-amber-100',
  Biryani: 'from-rose-100 via-orange-50 to-amber-100',
  Chinese: 'from-red-100 via-orange-50 to-yellow-50',
  'Street Food': 'from-yellow-100 via-amber-50 to-orange-100',
  Healthy: 'from-emerald-100 via-teal-50 to-green-100',
  Desserts: 'from-pink-100 via-rose-50 to-orange-50',
  Seafood: 'from-sky-100 via-cyan-50 to-blue-100',
};

const CUISINE_EMOJI: Record<string, string> = {
  'South Indian': '🥞',
  'North Indian': '🍛',
  Biryani: '🍚',
  Chinese: '🍜',
  'Street Food': '🌮',
  Healthy: '🥗',
  Desserts: '🍨',
  Seafood: '🦐',
};

export default function RestaurantCard({ restaurant }: { restaurant: Restaurant }) {
  const grad = CUISINE_GRADIENTS[restaurant.cuisine] || 'from-orange-100 to-amber-50';
  const emoji = CUISINE_EMOJI[restaurant.cuisine] || '🍽️';
  const priceMarks = '₹'.repeat(Math.max(1, Math.min(4, restaurant.price_band)));

  return (
    <Link
      to={`/restaurants/${restaurant.id}`}
      className="group flex flex-col overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-xs transition duration-200 hover:-translate-y-0.5 hover:border-orange-200 hover:shadow-md"
    >
      <div className={`relative flex h-32 items-center justify-between bg-gradient-to-br ${grad} px-5`}>
        <span className="text-5xl drop-shadow-sm transition group-hover:scale-110">{emoji}</span>
        <div className="flex flex-col items-end gap-1.5">
          <span
            className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide ${
              restaurant.is_open
                ? 'bg-emerald-600 text-white'
                : 'bg-slate-800/85 text-white'
            }`}
          >
            {restaurant.is_open ? 'Open' : 'Closed'}
          </span>
          <span className="rounded-full bg-white/90 px-2 py-0.5 text-[11px] font-semibold text-slate-700 backdrop-blur-sm">
            {restaurant.id}
          </span>
        </div>
        {restaurant.data_safety_warning && (
          <span
            className="absolute bottom-2 left-3 inline-flex items-center gap-1 rounded-full bg-amber-100/95 px-2 py-0.5 text-[10px] font-semibold text-amber-800"
            title={restaurant.data_safety_warning}
          >
            <ShieldAlert className="h-3 w-3" /> Untrusted text filtered
          </span>
        )}
      </div>

      <div className="flex flex-1 flex-col p-4">
        <div className="flex items-start justify-between gap-2">
          <h3 className="font-display text-base font-bold text-slate-900 group-hover:text-[#E84312] transition">
            {restaurant.name}
          </h3>
          <span className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-emerald-50 px-2 py-0.5 text-xs font-bold text-emerald-700">
            <Star className="h-3 w-3 fill-emerald-600 text-emerald-600" />
            {restaurant.rating.toFixed(1)}
          </span>
        </div>

        <p className="mt-1 text-xs font-medium text-slate-500">
          {restaurant.cuisine} • {priceMarks} • {restaurant.open_hours}
        </p>

        <p className="mt-2 line-clamp-2 text-xs text-slate-600">{restaurant.description}</p>

        <div className="mt-auto flex items-center justify-between pt-4 text-xs text-slate-500 border-t border-slate-100 mt-3">
          <span className="inline-flex items-center gap-1">
            <MapPin className="h-3.5 w-3.5 text-slate-400" />
            {restaurant.city} ({restaurant.distance_km} km)
          </span>
          <span className="inline-flex items-center gap-1 font-semibold text-slate-700">
            <Clock className="h-3.5 w-3.5 text-[#FF5722]" />
            ~{restaurant.eta_minutes}m est.
          </span>
        </div>
      </div>
    </Link>
  );
}
