import React, { useState } from 'react';
import { Plus, Flame, Star, ShieldAlert, Check, Clock } from 'lucide-react';
import type { Dish } from '../types';

export default function DishCard({
  dish,
  onAdd,
  disabled,
}: {
  dish: Dish;
  onAdd: (dish: Dish) => Promise<void>;
  disabled?: boolean;
}) {
  const [adding, setAdding] = useState(false);
  const [added, setAdded] = useState(false);

  const handleAdd = async () => {
    setAdding(true);
    try {
      await onAdd(dish);
      setAdded(true);
      setTimeout(() => setAdded(false), 1500);
    } finally {
      setAdding(false);
    }
  };

  const blocked = !dish.diet_compatible || !dish.allergen_safe || !dish.is_available;

  return (
    <div
      className={`flex flex-col justify-between rounded-2xl border bg-white p-4 transition ${
        blocked
          ? 'border-slate-200/70 bg-slate-50/70 opacity-85'
          : 'border-slate-200/80 shadow-xs hover:border-orange-200 hover:shadow-sm'
      }`}
    >
      <div>
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-1.5 flex-wrap">
            <span
              className={`inline-flex h-4 w-4 items-center justify-center rounded-sm border-2 ${
                dish.veg_type === 'veg'
                  ? 'border-emerald-600'
                  : dish.veg_type === 'egg'
                  ? 'border-amber-500'
                  : 'border-red-600'
              }`}
              title={dish.veg_type}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  dish.veg_type === 'veg'
                    ? 'bg-emerald-600'
                    : dish.veg_type === 'egg'
                    ? 'bg-amber-500'
                    : 'bg-red-600'
                }`}
              />
            </span>
            <span className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">
              {dish.id}
            </span>
            {dish.jain_friendly && (
              <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-700">
                Jain
              </span>
            )}
          </div>
          <span className="inline-flex items-center gap-0.5 text-xs font-bold text-slate-700">
            <Star className="h-3 w-3 fill-amber-400 text-amber-400" />
            {dish.rating.toFixed(1)}
          </span>
        </div>

        <h4 className="mt-2 font-display text-sm font-bold text-slate-900">{dish.name}</h4>
        {dish.restaurant_name && (
          <p className="text-[11px] font-medium text-slate-500">{dish.restaurant_name}</p>
        )}

        <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] text-slate-500">
          <span className="inline-flex items-center gap-0.5">
            <Clock className="h-3 w-3" /> {dish.prep_minutes}m prep
          </span>
          {dish.spice_level > 0 && (
            <span className="inline-flex items-center gap-0.5 text-orange-600 font-medium">
              <Flame className="h-3 w-3" /> {dish.spice_level}/5
            </span>
          )}
        </div>

        <div className="mt-2 flex flex-wrap gap-1">
          {!dish.allergens_known ? (
            <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
              Allergens unknown
            </span>
          ) : dish.allergens && dish.allergens.length > 0 ? (
            dish.allergens.map((a) => (
              <span
                key={a}
                className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                  dish.conflicting_allergens?.includes(a)
                    ? 'bg-red-100 text-red-700'
                    : 'bg-slate-100 text-slate-600'
                }`}
              >
                {a}
              </span>
            ))
          ) : (
            <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-500">
              No listed allergens
            </span>
          )}
        </div>

        {(dish.diet_note || dish.allergen_warning) && (
          <p className="mt-2 flex items-start gap-1 rounded-lg bg-red-50 px-2 py-1 text-[11px] text-red-700">
            <ShieldAlert className="h-3.5 w-3.5 shrink-0 mt-0.5" />
            <span>{dish.diet_note || dish.allergen_warning}</span>
          </p>
        )}
      </div>

      <div className="mt-4 flex items-center justify-between pt-3 border-t border-slate-100">
        <span className="font-display text-base font-extrabold text-slate-900">
          ₹{dish.price.toFixed(0)}
        </span>
        <button
          type="button"
          onClick={handleAdd}
          disabled={adding || disabled || blocked}
          className={`inline-flex items-center gap-1 rounded-full px-3.5 py-1.5 text-xs font-bold transition ${
            added
              ? 'bg-emerald-600 text-white'
              : blocked || disabled
              ? 'cursor-not-allowed bg-slate-200 text-slate-400'
              : 'bg-[#FF5722] text-white shadow-xs hover:bg-[#E84312]'
          }`}
        >
          {added ? (
            <>
              <Check className="h-3.5 w-3.5" /> Added
            </>
          ) : blocked ? (
            'Restricted'
          ) : (
            <>
              <Plus className="h-3.5 w-3.5" /> {adding ? '...' : 'Add'}
            </>
          )}
        </button>
      </div>
    </div>
  );
}
