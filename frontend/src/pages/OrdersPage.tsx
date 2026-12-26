import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Clock, ArrowRight, Loader2, Package } from 'lucide-react';
import { apiFetch } from '../api';
import { useAuth } from '../context/AuthContext';
import type { Order } from '../types';

const STATUS_STYLE: Record<string, string> = {
  PLACED: 'bg-blue-100 text-blue-700',
  ACCEPTED: 'bg-indigo-100 text-indigo-700',
  PREPARING: 'bg-amber-100 text-amber-800',
  OUT_FOR_DELIVERY: 'bg-orange-100 text-[#E84312]',
  DELIVERED: 'bg-emerald-100 text-emerald-700',
  CANCELLED: 'bg-red-100 text-red-700',
};

export default function OrdersPage() {
  const { user } = useAuth();
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user) return;
    apiFetch<{ orders: Order[] }>('/api/orders')
      .then((res) => setOrders(res.orders))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [user]);

  if (!user) {
    return (
      <div className="mx-auto max-w-xl px-4 py-20 text-center space-y-4">
        <Package className="mx-auto h-12 w-12 text-slate-300" />
        <h1 className="font-display text-2xl font-bold text-slate-900">Sign in to view your orders</h1>
        <Link to="/login" className="inline-block rounded-full bg-[#FF5722] px-6 py-3 text-sm font-bold text-white">
          Sign In
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      <div>
        <h1 className="font-display text-3xl font-extrabold text-slate-900">Order History</h1>
        <p className="text-sm text-slate-600">Track active orders in real time or view past receipts.</p>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-16 text-slate-500 gap-2">
          <Loader2 className="h-5 w-5 animate-spin text-[#FF5722]" /> Loading orders...
        </div>
      ) : orders.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center space-y-3">
          <Clock className="mx-auto h-10 w-10 text-slate-300" />
          <p className="font-display text-lg font-bold text-slate-900">No orders yet</p>
          <Link to="/discover" className="inline-block rounded-full bg-[#FF5722] px-5 py-2.5 text-sm font-bold text-white">
            Order Your First Meal
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {orders.map((o) => (
            <Link
              key={o.order_id}
              to={`/orders/${o.order_id}`}
              className="block rounded-2xl border border-slate-200/80 bg-white p-5 shadow-xs hover:border-orange-300 hover:shadow-sm transition"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-mono text-xs font-bold text-slate-500">{o.order_id}</span>
                    <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${STATUS_STYLE[o.status] || 'bg-slate-100'}`}>
                      {o.status}
                    </span>
                  </div>
                  <h3 className="mt-1 font-display text-base font-bold text-slate-900">
                    {o.restaurant_name}
                  </h3>
                  <p className="text-xs text-slate-600 mt-0.5">
                    {o.items.map((i) => `${i.quantity}x ${i.name}`).join(', ')}
                  </p>
                </div>

                <div className="text-right">
                  <p className="font-display text-lg font-extrabold text-slate-900">
                    ₹{o.total.toFixed(2)}
                  </p>
                  <p className="text-xs text-slate-500">{o.eta_label}</p>
                  <span className="mt-2 inline-flex items-center gap-1 text-xs font-bold text-[#E84312]">
                    Track <ArrowRight className="h-3.5 w-3.5" />
                  </span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
