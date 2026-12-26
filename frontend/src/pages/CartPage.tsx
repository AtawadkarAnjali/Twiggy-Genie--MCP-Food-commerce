import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ShoppingBag,
  Trash2,
  Plus,
  Minus,
  ShieldAlert,
  CheckCircle2,
  Clock,
  AlertTriangle,
} from 'lucide-react';
import { apiFetch } from '../api';
import { useAuth } from '../context/AuthContext';
import type { Order, OrderPreview } from '../types';

export default function CartPage() {
  const { user, cart, refreshCart } = useAuth();
  const navigate = useNavigate();
  const [preview, setPreview] = useState<OrderPreview | null>(null);
  const [address, setAddress] = useState('');
  const [hvConfirmed, setHvConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  if (!user) {
    return (
      <div className="mx-auto max-w-xl px-4 py-20 text-center space-y-4">
        <ShoppingBag className="mx-auto h-12 w-12 text-slate-300" />
        <h1 className="font-display text-2xl font-bold text-slate-900">Sign in to view your cart</h1>
        <Link to="/login" className="inline-block rounded-full bg-[#FF5722] px-6 py-3 text-sm font-bold text-white">
          Sign In
        </Link>
      </div>
    );
  }

  const updateQty = async (dishId: string, qty: number) => {
    setError('');
    setPreview(null);
    try {
      await apiFetch(`/api/cart/items/${dishId}`, {
        method: 'PATCH',
        body: JSON.stringify({ quantity: qty }),
      });
      await refreshCart();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to update quantity');
    }
  };

  const clearCart = async () => {
    setError('');
    setPreview(null);
    await apiFetch('/api/cart', { method: 'DELETE' });
    await refreshCart();
  };

  const handlePreview = async () => {
    setBusy(true);
    setError('');
    setHvConfirmed(false);
    try {
      const p = await apiFetch<OrderPreview>('/api/orders/preview', {
        method: 'POST',
        body: JSON.stringify({ delivery_address: address.trim() || undefined }),
      });
      setPreview(p);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Preview failed');
    } finally {
      setBusy(false);
    }
  };

  const handlePlaceOrder = async () => {
    if (!preview) return;
    setBusy(true);
    setError('');
    try {
      const order = await apiFetch<Order>('/api/orders', {
        method: 'POST',
        body: JSON.stringify({
          confirmation_id: preview.confirmation_id,
          high_value_confirmed: hvConfirmed,
        }),
      });
      await refreshCart();
      navigate(`/orders/${order.order_id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not place order');
    } finally {
      setBusy(false);
    }
  };

  if (!cart || cart.items.length === 0) {
    return (
      <div className="mx-auto max-w-xl px-4 py-20 text-center space-y-4">
        <ShoppingBag className="mx-auto h-12 w-12 text-slate-300" />
        <h1 className="font-display text-2xl font-bold text-slate-900">Your cart is empty</h1>
        <p className="text-sm text-slate-500">Explore restaurants or ask Genie AI for recommendations.</p>
        <div className="flex justify-center gap-3">
          <Link to="/discover" className="rounded-full bg-[#FF5722] px-5 py-2.5 text-sm font-bold text-white">
            Browse Food
          </Link>
          <Link to="/genie" className="rounded-full border border-slate-300 px-5 py-2.5 text-sm font-bold text-slate-700">
            Ask Genie AI
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-3xl font-extrabold text-slate-900">Your Cart</h1>
          <p className="text-sm text-slate-600">
            Ordering from <strong>{cart.restaurant?.name}</strong> ({cart.restaurant?.city})
          </p>
        </div>
        <button
          onClick={clearCart}
          className="inline-flex items-center gap-1.5 rounded-full border border-red-200 px-3.5 py-1.5 text-xs font-semibold text-red-600 hover:bg-red-50"
        >
          <Trash2 className="h-3.5 w-3.5" /> Clear Cart
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      {cart.warnings.map((w, i) => (
        <div key={i} className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs font-medium text-amber-800">
          <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
          <span>{w}</span>
        </div>
      ))}

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7 space-y-3">
          {cart.items.map((it) => (
            <div key={it.dish_id} className="flex items-center justify-between rounded-2xl border border-slate-200/80 bg-white p-4 shadow-xs">
              <div>
                <p className="font-display text-sm font-bold text-slate-900">{it.name}</p>
                <p className="text-xs text-slate-500">
                  ₹{it.unit_price.toFixed(0)} each • {it.dish_id} • {it.veg_type}
                </p>
              </div>
              <div className="flex items-center gap-3">
                <div className="flex items-center rounded-full border border-slate-200 bg-slate-50">
                  <button
                    onClick={() => updateQty(it.dish_id, it.quantity - 1)}
                    className="p-2 text-slate-600 hover:text-[#FF5722]"
                  >
                    <Minus className="h-3.5 w-3.5" />
                  </button>
                  <span className="w-7 text-center text-sm font-bold">{it.quantity}</span>
                  <button
                    onClick={() => updateQty(it.dish_id, it.quantity + 1)}
                    className="p-2 text-slate-600 hover:text-[#FF5722]"
                  >
                    <Plus className="h-3.5 w-3.5" />
                  </button>
                </div>
                <span className="w-16 text-right font-display text-sm font-bold text-slate-900">
                  ₹{it.line_total.toFixed(0)}
                </span>
              </div>
            </div>
          ))}

          <div className="rounded-2xl border border-slate-200/80 bg-white p-4 space-y-2">
            <label className="block text-xs font-bold text-slate-700">
              Delivery Address (optional override)
            </label>
            <input
              type="text"
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              placeholder={`Leave blank to use default address in ${user.city}`}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-sm focus:border-[#FF5722] focus:outline-none"
            />
          </div>
        </div>

        <div className="lg:col-span-5">
          <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-xs space-y-4">
            <h2 className="font-display text-lg font-bold text-slate-900">Bill Summary</h2>
            <div className="space-y-2 text-sm text-slate-600">
              <div className="flex justify-between">
                <span>Item Subtotal</span>
                <span>₹{cart.subtotal.toFixed(2)}</span>
              </div>
              <div className="flex justify-between">
                <span>GST (5%)</span>
                <span>₹{cart.tax.toFixed(2)}</span>
              </div>
              <div className="flex justify-between">
                <span>Delivery Fee</span>
                <span>{cart.delivery_fee === 0 ? 'FREE' : `₹${cart.delivery_fee.toFixed(2)}`}</span>
              </div>
              <div className="flex justify-between border-t border-slate-200 pt-2 text-base font-extrabold text-slate-900">
                <span>Total</span>
                <span>₹{cart.total.toFixed(2)}</span>
              </div>
            </div>

            {cart.eta && (
              <div className="flex items-center gap-2 rounded-xl bg-slate-50 px-3 py-2 text-xs text-slate-600">
                <Clock className="h-4 w-4 text-[#FF5722]" />
                <span>
                  {cart.eta.eta_label} ({cart.eta.prep_minutes}m prep + {cart.eta.travel_minutes}m travel)
                </span>
              </div>
            )}

            {!preview ? (
              <button
                onClick={handlePreview}
                disabled={busy}
                className="w-full rounded-full bg-[#FF5722] py-3 text-sm font-bold text-white shadow-sm hover:bg-[#E84312] disabled:opacity-60"
              >
                {busy ? 'Generating Confirmation...' : 'Preview Order & Get Confirmation ID'}
              </button>
            ) : (
              <div className="space-y-3 rounded-2xl border border-emerald-200 bg-emerald-50/70 p-4">
                <div className="flex items-center gap-2 text-emerald-800 text-xs font-bold">
                  <CheckCircle2 className="h-4 w-4" />
                  Order Preview Ready (Single-Use Token)
                </div>
                <p className="font-mono text-[11px] bg-white border border-emerald-200 rounded-lg px-2.5 py-1.5 break-all text-slate-700">
                  {preview.confirmation_id}
                </p>
                <p className="text-xs text-slate-600">
                  Delivering to: <strong>{preview.delivery_address}</strong>
                </p>

                {preview.requires_high_value_confirm && (
                  <label className="flex items-start gap-2 rounded-xl border border-amber-300 bg-amber-50 p-2.5 text-xs text-amber-900 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={hvConfirmed}
                      onChange={(e) => setHvConfirmed(e.target.checked)}
                      className="mt-0.5 accent-[#FF5722]"
                    />
                    <span>
                      <ShieldAlert className="inline h-3.5 w-3.5 mr-1" />
                      This order exceeds <strong>₹2,000</strong>. I explicitly confirm placing an order for{' '}
                      <strong>₹{preview.total.toFixed(2)}</strong>.
                    </span>
                  </label>
                )}

                <button
                  onClick={handlePlaceOrder}
                  disabled={busy || (preview.requires_high_value_confirm && !hvConfirmed)}
                  className="w-full rounded-full bg-emerald-600 py-3 text-sm font-bold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-50"
                >
                  {busy ? 'Placing Order...' : `Confirm & Place Order (₹${preview.total.toFixed(2)})`}
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
