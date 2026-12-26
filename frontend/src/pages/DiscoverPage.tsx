import React, { useEffect, useState } from 'react';
import { Search, CloudSun, SlidersHorizontal, Loader2 } from 'lucide-react';
import { apiFetch } from '../api';
import { useAuth } from '../context/AuthContext';
import type { Restaurant } from '../types';
import RestaurantCard from '../components/RestaurantCard';

interface WeatherInfo {
  city: string;
  available: boolean;
  temperature_c: number | null;
  condition: string;
  recommended_cuisines: string[];
  message: string;
}

export default function DiscoverPage() {
  const { user } = useAuth();
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [cities, setCities] = useState<string[]>([]);
  const [cuisines, setCuisines] = useState<string[]>([]);
  const [weather, setWeather] = useState<WeatherInfo | null>(null);

  const [query, setQuery] = useState('');
  const [city, setCity] = useState(user?.city || '');
  const [cuisine, setCuisine] = useState('');
  const [diet, setDiet] = useState(user?.diet || '');
  const [minRating, setMinRating] = useState('');
  const [maxPrice, setMaxPrice] = useState('');
  const [openOnly, setOpenOnly] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [total, setTotal] = useState(0);

  useEffect(() => {
    apiFetch<{ cities: string[]; cuisines: string[] }>('/api/meta/filters')
      .then((m) => {
        setCities(m.cities);
        setCuisines(m.cuisines);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    const targetCity = city || user?.city || 'Bengaluru';
    apiFetch<WeatherInfo>(`/api/weather?city=${encodeURIComponent(targetCity)}`)
      .then(setWeather)
      .catch(() => setWeather(null));
  }, [city, user?.city]);

  useEffect(() => {
    const params = new URLSearchParams();
    if (query.trim()) params.set('query', query.trim());
    if (city) params.set('city', city);
    if (cuisine) params.set('cuisine', cuisine);
    if (diet) params.set('diet', diet);
    if (minRating) params.set('min_rating', minRating);
    if (maxPrice) params.set('max_price', maxPrice);
    if (openOnly) params.set('open_only', 'true');
    params.set('limit', '60');

    setLoading(true);
    setError('');
    apiFetch<{ total: number; restaurants: Restaurant[] }>(`/api/restaurants?${params.toString()}`)
      .then((res) => {
        setRestaurants(res.restaurants);
        setTotal(res.total);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'Failed to load restaurants'))
      .finally(() => setLoading(false));
  }, [query, city, cuisine, diet, minRating, maxPrice, openOnly]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-extrabold text-slate-900">
            Discover Restaurants
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Showing {restaurants.length} of {total} restaurants from the official Twiggy dataset.
          </p>
        </div>

        {weather && (
          <div className="flex items-center gap-3 rounded-2xl border border-orange-200/80 bg-orange-50/70 px-4 py-2.5 text-xs text-slate-700 max-w-md">
            <CloudSun className="h-5 w-5 shrink-0 text-[#FF5722]" />
            <div>
              <p className="font-bold text-slate-900">
                {weather.available ? `${weather.city} • ${weather.condition} (${weather.temperature_c}°C)` : `${weather.city} Picks`}
              </p>
              <p className="text-slate-600">{weather.message}</p>
            </div>
          </div>
        )}
      </div>

      {/* Filters */}
      <div className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-xs space-y-3">
        <div className="grid gap-3 md:grid-cols-12">
          <div className="relative md:col-span-4">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search restaurant, cuisine, or dish..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50 pl-9 pr-3 py-2 text-sm focus:border-[#FF5722] focus:bg-white focus:outline-none"
            />
          </div>

          <select
            value={city}
            onChange={(e) => setCity(e.target.value)}
            className="md:col-span-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm focus:border-[#FF5722] focus:outline-none"
          >
            <option value="">All Cities</option>
            {cities.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>

          <select
            value={cuisine}
            onChange={(e) => setCuisine(e.target.value)}
            className="md:col-span-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm focus:border-[#FF5722] focus:outline-none"
          >
            <option value="">All Cuisines</option>
            {cuisines.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>

          <select
            value={diet}
            onChange={(e) => setDiet(e.target.value)}
            className="md:col-span-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm focus:border-[#FF5722] focus:outline-none"
          >
            <option value="">Any Diet</option>
            <option value="veg">Veg Only</option>
            <option value="jain">Jain Friendly</option>
            <option value="eggetarian">Eggetarian</option>
            <option value="nonveg">All (Non-Veg)</option>
          </select>

          <select
            value={minRating}
            onChange={(e) => setMinRating(e.target.value)}
            className="md:col-span-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm focus:border-[#FF5722] focus:outline-none"
          >
            <option value="">Any Rating</option>
            <option value="4.5">4.5+ Stars</option>
            <option value="4.0">4.0+ Stars</option>
            <option value="3.5">3.5+ Stars</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1 text-xs">
          <div className="flex flex-wrap items-center gap-3">
            <span className="inline-flex items-center gap-1 font-semibold text-slate-500">
              <SlidersHorizontal className="h-3.5 w-3.5" /> Quick filters:
            </span>
            <label className="inline-flex items-center gap-1.5 cursor-pointer font-medium text-slate-700">
              <input
                type="checkbox"
                checked={openOnly}
                onChange={(e) => setOpenOnly(e.target.checked)}
                className="accent-[#FF5722]"
              />
              Open now only
            </label>
            <input
              type="number"
              min={50}
              placeholder="Max dish ₹"
              value={maxPrice}
              onChange={(e) => setMaxPrice(e.target.value)}
              className="w-28 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs focus:border-[#FF5722] focus:outline-none"
            />
          </div>
          <button
            type="button"
            onClick={() => {
              setQuery('');
              setCity('');
              setCuisine('');
              setDiet('');
              setMinRating('');
              setMaxPrice('');
              setOpenOnly(false);
            }}
            className="font-semibold text-[#E84312] hover:underline"
          >
            Reset filters
          </button>
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-20 text-slate-500 gap-2">
          <Loader2 className="h-5 w-5 animate-spin text-[#FF5722]" /> Loading restaurants...
        </div>
      ) : error ? (
        <div className="rounded-2xl border border-red-200 bg-red-50 p-6 text-center text-sm text-red-700">
          {error}
        </div>
      ) : restaurants.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center">
          <p className="font-display text-lg font-bold text-slate-900">No restaurants match your filters</p>
          <p className="mt-1 text-sm text-slate-500">Try clearing a filter or switching cities.</p>
        </div>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {restaurants.map((r) => (
            <RestaurantCard key={r.id} restaurant={r} />
          ))}
        </div>
      )}
    </div>
  );
}
