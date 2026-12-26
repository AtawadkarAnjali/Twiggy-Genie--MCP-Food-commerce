import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Clock, MapPin, Radio, Loader2, XCircle } from 'lucide-react';
import { apiFetch, getApiBase, getToken } from '../api';
import type { Order } from '../types';
import OrderStatusStepper from '../components/OrderStatusStepper';

export default function OrderTrackingPage() {
  const { orderId } = useParams<{ orderId: string }>();
  const [order, setOrder] = useState<Order | null>(null);
  const [error, setError] = useState('');
  const [liveMode, setLiveMode] = useState<'sse' | 'polling'>('sse');
  const [cancelling, setCancelling] = useState(false);

  useEffect(() => {
    if (!orderId) return;
    let closed = false;
    let pollTimer: number | null = null;

    apiFetch<Order>(`/api/orders/${orderId}`)
      .then((data) => {
        if (!closed) setOrder(data);
      })
      .catch((e) => {
        if (!closed) setError(e instanceof Error ? e.message : 'Order not found');
      });

    // Bonus F: SSE Live tracking with automatic polling fallback
    const token = getToken();
    let es: EventSource | null = null;
    if (token && typeof EventSource !== 'undefined') {
      es = new EventSource(
        `${getApiBase()}/api/orders/${orderId}/stream?token=${encodeURIComponent(token)}`
      );
      es.onmessage = (ev) => {
        try {
          const data = JSON.parse(ev.data) as Order;
          if (!closed) {
            setOrder(data);
            setLiveMode('sse');
          }
        } catch {
          // ignore
        }
      };
      es.onerror = () => {
        es?.close();
        if (!closed) {
          setLiveMode('polling');
          pollTimer = window.setInterval(() => {
            apiFetch<Order>(`/api/orders/${orderId}`)
              .then((d) => !closed && setOrder(d))
              .catch(() => {});
          }, 5000);
        }
      };
    }

    return () => {
      closed = true;
      es?.close();
      if (pollTimer) clearInterval(pollTimer);
    };
  }, [orderId]);

  const handleCancel = async () => {
    if (!order) return;
    setCancelling(true);
    setError('');
    try {
      const updated = await apiFetch<Order>(`/api/orders/${order.order_id}/cancel`, {
        method: 'POST',
        body: JSON.stringify({ reason: 'Cancelled from tracking page' }),
      });
      setOrder(updated);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Cannot cancel order');
    } finally {
      setCancelling(false);
    }
  };

  if (!order && !error) {
    return (
      <div className="flex items-center justify-center py-24 text-slate-500 gap-2">
        <Loader2 className="h-5 w-5 animate-spin text-[#FF5722]" /> Loading order...
      </div>
    );
  }

  if (error && !order) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16 text-center text-red-700">
        {error}
      </div>
    );
  }

  if (!order) return null;

  return (
    <div className="mx-auto max-w-3xl px-4 py-8 sm:px-6 space-y-6">
      <Link to="/orders" className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-600 hover:text-[#E84312]">
        <ArrowLeft className="h-4 w-4" /> All Orders
      </Link>

      <div className="rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs space-y-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="font-mono text-xs font-bold text-slate-400">{order.order_id}</p>
            <h1 className="font-display text-2xl font-extrabold text-slate-900">
              {order.restaurant_name}
            </h1>
            <p className="mt-1 inline-flex items-center gap-1 text-xs text-slate-500">
              <MapPin className="h-3.5 w-3.5" /> {order.delivery_address}
            </p>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1 text-[11px] font-bold text-emerald-700">
            <Radio className="h-3.5 w-3.5 animate-pulse" />
            Live ({liveMode.toUpperCase()})
          </span>
        </div>

        <OrderStatusStepper status={order.status} />

        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-orange-50/70 border border-orange-100 p-4 text-sm">
          <div className="inline-flex items-center gap-2 font-semibold text-slate-800">
            <Clock className="h-5 w-5 text-[#FF5722]" />
            <span>{order.eta_label}</span>
          </div>
          <span className="text-xs text-slate-500">
            Prep: {order.prep_minutes}m + Travel: {order.travel_minutes}m ({order.distance_km} km)
          </span>
        </div>

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-xs font-semibold text-red-700">
            {error}
          </div>
        )}

        <div className="space-y-2 border-t border-slate-100 pt-4">
          <h2 className="font-display text-sm font-bold text-slate-900">Order Timeline</h2>
          <div className="space-y-2">
            {order.timeline.map((ev, i) => (
              <div key={i} className="flex items-start justify-between gap-4 text-xs">
                <div>
                  <span className="font-bold text-slate-800">{ev.status}</span>
                  <span className="ml-2 text-slate-600">{ev.note}</span>
                </div>
                <span className="shrink-0 font-mono text-[10px] text-slate-400">
                  {new Date(ev.timestamp).toLocaleTimeString()}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="border-t border-slate-100 pt-4 space-y-1.5 text-sm">
          {order.items.map((i) => (
            <div key={i.dish_id} className="flex justify-between text-slate-600">
              <span>{i.quantity}x {i.name}</span>
              <span>₹{i.line_total.toFixed(2)}</span>
            </div>
          ))}
          <div className="flex justify-between pt-2 border-t border-slate-100 font-extrabold text-slate-900">
            <span>Total Paid (incl. GST & Delivery)</span>
            <span>₹{order.total.toFixed(2)}</span>
          </div>
        </div>

        {order.can_cancel && (
          <button
            onClick={handleCancel}
            disabled={cancelling}
            className="inline-flex items-center gap-2 rounded-full border border-red-300 bg-red-50 px-5 py-2.5 text-xs font-bold text-red-700 hover:bg-red-100"
          >
            <XCircle className="h-4 w-4" />
            {cancelling ? 'Cancelling...' : 'Cancel Eligible Order'}
          </button>
        )}
      </div>
    </div>
  );
}
