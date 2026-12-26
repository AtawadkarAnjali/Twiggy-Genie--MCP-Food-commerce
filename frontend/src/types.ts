export interface Address {
  id: string;
  label: string;
  street: string;
  city: string;
  lat?: number | null;
  lng?: number | null;
  is_default: boolean;
}

export interface UserProfile {
  id: string;
  email: string;
  name: string;
  diet: 'veg' | 'jain' | 'eggetarian' | 'nonveg';
  allergens: string[];
  city: string;
  budget: number;
  preferred_cuisines: string[];
  frequent_dishes: Record<string, number>;
  preferred_language: string;
  is_eval_user?: boolean;
  addresses?: Address[];
}

export interface Restaurant {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  description: string;
  rating: number;
  open_hours: string;
  is_open: boolean;
  price_band: number;
  lat: number;
  lng: number;
  eta_minutes: number;
  eta_label: string;
  distance_km: number;
  is_eta_estimate: boolean;
  starting_price?: number;
  matching_dishes_count?: number;
  data_safety_warning?: string | null;
}

export interface Dish {
  id: string;
  restaurant_id: string;
  name: string;
  category?: string | null;
  veg_type: 'veg' | 'egg' | 'nonveg';
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[] | null;
  allergens_known: boolean;
  allergen_warning?: string | null;
  ingredients?: string[] | null;
  price: number;
  prep_minutes: number;
  rating: number;
  is_available: boolean;
  diet_compatible: boolean;
  diet_note?: string | null;
  allergen_safe: boolean;
  conflicting_allergens: string[];
  restaurant_name?: string;
  eta_label?: string;
}

export interface CartItem {
  dish_id: string;
  name: string;
  veg_type: string;
  jain_friendly: boolean;
  allergens: string[] | null;
  allergens_known: boolean;
  quantity: number;
  unit_price: number;
  line_total: number;
  prep_minutes: number;
  is_available: boolean;
}

export interface EtaInfo {
  distance_km: number;
  prep_minutes: number;
  travel_minutes: number;
  eta_minutes: number;
  eta_label: string;
  is_estimate: boolean;
}

export interface Cart {
  restaurant: Restaurant | null;
  items: CartItem[];
  item_count: number;
  subtotal: number;
  tax: number;
  tax_rate: number;
  delivery_fee: number;
  total: number;
  currency: string;
  eta: EtaInfo | null;
  exceeds_user_budget: boolean;
  requires_high_value_confirm: boolean;
  warnings: string[];
}

export interface OrderPreview {
  confirmation_id: string;
  restaurant_id: string;
  restaurant_name: string;
  delivery_address: string;
  delivery_city: string;
  items: CartItem[];
  item_count: number;
  subtotal: number;
  tax: number;
  delivery_fee: number;
  total: number;
  currency: string;
  eta: EtaInfo;
  requires_high_value_confirm: boolean;
  high_value_threshold: number;
  expires_at: string;
  expires_in_seconds: number;
  warnings: string[];
  next_step: string;
}

export interface OrderEvent {
  status: string;
  note: string;
  timestamp: string;
}

export interface Order {
  id: string;
  order_id: string;
  restaurant_id: string;
  restaurant_name: string;
  status: 'PLACED' | 'ACCEPTED' | 'PREPARING' | 'OUT_FOR_DELIVERY' | 'DELIVERED' | 'CANCELLED';
  delivery_address: string;
  delivery_city: string;
  items: CartItem[];
  subtotal: number;
  tax: number;
  delivery_fee: number;
  total: number;
  currency: string;
  prep_minutes: number;
  travel_minutes: number;
  distance_km: number;
  eta_minutes: number;
  remaining_eta_minutes: number;
  eta_label: string;
  is_eta_estimate: boolean;
  can_cancel: boolean;
  cancel_reason?: string | null;
  placed_at: string;
  updated_at: string;
  delivered_at?: string | null;
  timeline: OrderEvent[];
}

export interface ToolTraceItem {
  tool: string;
  arguments: Record<string, unknown>;
  result_summary: string;
  status: 'ok' | 'error' | 'blocked';
  latency_ms: number;
}

export interface ChatResponse {
  reply: string;
  trace: ToolTraceItem[];
  cards: {
    restaurants?: Restaurant[];
    dishes?: Dish[];
    cart?: Cart;
    preview?: OrderPreview;
    order?: Order;
    needs_high_value_confirm?: { total: number; threshold: number; confirmation_id: string };
  };
  mode: string;
  model?: string;
  latency_ms: number;
  language: string;
  session_id: string;
  config_warning?: string | null;
}

export interface GroupOrder {
  id: string;
  share_code: string;
  owner_id: string;
  title: string;
  status: string;
  restaurant: { id: string; name: string; city: string; cuisine: string; is_open: boolean } | null;
  items: {
    id: number;
    participant_name: string;
    dish_id: string;
    dish_name: string;
    veg_type: string;
    quantity: number;
    unit_price: number;
    line_total: number;
  }[];
  subtotal: number;
  participant_count: number;
  created_at: string;
}
