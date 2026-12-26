import React from 'react';
import { CheckCircle2, ChefHat, Bike, PackageCheck, ClipboardCheck, XCircle } from 'lucide-react';

const STAGES = [
  { key: 'PLACED', label: 'Placed', icon: ClipboardCheck },
  { key: 'ACCEPTED', label: 'Accepted', icon: CheckCircle2 },
  { key: 'PREPARING', label: 'Preparing', icon: ChefHat },
  { key: 'OUT_FOR_DELIVERY', label: 'Out for Delivery', icon: Bike },
  { key: 'DELIVERED', label: 'Delivered', icon: PackageCheck },
];

export default function OrderStatusStepper({ status }: { status: string }) {
  if (status === 'CANCELLED') {
    return (
      <div className="flex items-center gap-3 rounded-2xl border border-red-200 bg-red-50 p-4 text-red-700">
        <XCircle className="h-6 w-6 shrink-0" />
        <div>
          <p className="font-bold">Order Cancelled</p>
          <p className="text-xs text-red-600">This order was cancelled before kitchen preparation.</p>
        </div>
      </div>
    );
  }

  const activeIdx = STAGES.findIndex((s) => s.key === status);

  return (
    <div className="grid grid-cols-5 gap-2">
      {STAGES.map((stage, idx) => {
        const Icon = stage.icon;
        const done = idx <= activeIdx;
        const current = idx === activeIdx;
        return (
          <div key={stage.key} className="flex flex-col items-center text-center">
            <div
              className={`flex h-10 w-10 items-center justify-center rounded-full border-2 transition ${
                current
                  ? 'border-[#FF5722] bg-[#FF5722] text-white shadow-md shadow-orange-200 scale-105'
                  : done
                  ? 'border-emerald-500 bg-emerald-50 text-emerald-600'
                  : 'border-slate-200 bg-white text-slate-300'
              }`}
            >
              <Icon className="h-5 w-5" />
            </div>
            <span
              className={`mt-2 text-[11px] font-semibold ${
                current ? 'text-[#E84312]' : done ? 'text-emerald-700' : 'text-slate-400'
              }`}
            >
              {stage.label}
            </span>
          </div>
        );
      })}
    </div>
  );
}
