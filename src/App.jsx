import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowDownLeft, ArrowRight, BadgeCheck, Bot, Check, ChevronDown, ChevronRight,
  CircleHelp, Clock3, Coffee, Flame, Leaf, LoaderCircle, LockKeyhole, LogOut,
  MapPin, Minus, Plus, Search, Send, ShieldCheck, ShoppingBag, Sparkles,
  Star, Store, Trash2, Utensils, X,
} from "lucide-react";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";
const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];
const DIETS = ["veg", "nonveg", "jain", "eggetarian"];
const ORDER_STEPS = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"];

async function request(path, { token, ...options } = {}) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options?.headers,
    },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || data.error || `Request failed (${response.status})`);
  return data;
}

function Logo({ small = false }) {
  return <div className="flex items-center gap-2.5">
    <span className="grid h-9 w-9 place-items-center rounded-[13px] bg-[#c4ec67] text-[#243027]"><Sparkles size={19} strokeWidth={2.2} /></span>
    {!small && <span className="text-[17px] font-extrabold tracking-[-.7px]">twiggy<span className="text-[#729a3d]">genie</span></span>}
  </div>;
}

function PrimaryButton({ children, className = "", ...props }) {
  return <button className={`inline-flex items-center justify-center gap-2 rounded-full bg-[#273329] px-5 py-3 text-sm font-bold text-white transition hover:bg-[#405141] disabled:cursor-not-allowed disabled:opacity-50 ${className}`} {...props}>{children}</button>;
}

function Field({ label, ...props }) {
  return <label className="grid gap-1.5 text-xs font-semibold text-[#73796d]">{label}<input className="h-11 rounded-xl border border-[#e4e6dc] bg-white px-3 text-sm font-medium text-[#273329] outline-none transition focus:border-[#9ac552] focus:ring-2 focus:ring-[#dff2bc]" {...props} /></label>;
}

function Landing({ onStart }) {
  return <main className="grain min-h-screen overflow-hidden bg-[#f5f4ed]">
    <nav className="mx-auto flex max-w-7xl items-center justify-between px-6 py-6 lg:px-12">
      <Logo />
      <button onClick={onStart} className="flex items-center gap-2 rounded-full border border-[#daddd2] bg-white/70 px-4 py-2.5 text-sm font-bold hover:bg-white">Sign in <ArrowRight size={15} /></button>
    </nav>
    <section className="mx-auto grid max-w-7xl items-center gap-12 px-6 pb-16 pt-8 lg:grid-cols-[1.05fr_.95fr] lg:px-12 lg:pb-24 lg:pt-14">
      <div>
        <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-[#dfe5d3] bg-white/75 px-3.5 py-2 text-xs font-bold text-[#637b46]"><span className="h-2 w-2 rounded-full bg-[#91bd45]" /> A little more thoughtful food delivery</div>
        <h1 className="max-w-2xl text-5xl font-black leading-[1.04] tracking-[-3.4px] text-[#263229] sm:text-6xl lg:text-[76px]">Your cravings.<br /><span className="text-[#86ab47]">Your kind</span> of food.</h1>
        <p className="mt-6 max-w-lg text-lg leading-8 text-[#73796d]">Tell Genie what sounds good. It checks the menu against your diet, allergies, budget and time—then leaves the final yes to you.</p>
        <div className="mt-9 flex flex-wrap items-center gap-4">
          <PrimaryButton onClick={onStart} className="px-6 py-4">Meet your Genie <ArrowRight size={17} /></PrimaryButton>
          <span className="text-xs font-medium text-[#777d70]"><ShieldCheck size={15} className="mr-1 inline text-[#85a846]" />Your food rules are checked in code</span>
        </div>
        <div className="mt-14 flex gap-8 border-t border-[#e2e4d9] pt-6">
          <div><p className="text-2xl font-black">3,000<span className="text-[#91b553]">+</span></p><p className="mt-1 text-[11px] font-semibold uppercase tracking-wider text-[#848a7e]">real menu dishes</p></div>
          <div><p className="text-2xl font-black">120</p><p className="mt-1 text-[11px] font-semibold uppercase tracking-wider text-[#848a7e]">restaurants</p></div>
          <div><p className="text-2xl font-black">Your call</p><p className="mt-1 text-[11px] font-semibold uppercase tracking-wider text-[#848a7e]">before every order</p></div>
        </div>
      </div>
      <div className="relative mx-auto w-full max-w-[500px]">
        <div className="absolute -left-7 top-16 h-40 w-40 rounded-full bg-[#d8efad]/70 blur-3xl" />
        <div className="absolute -right-4 bottom-12 h-48 w-48 rounded-full bg-[#f6dcaa]/60 blur-3xl" />
        <div className="relative rotate-[1deg] rounded-[30px] border border-white bg-[#fffefa] p-5 shadow-[0_30px_90px_-40px_rgba(47,61,44,.3)] sm:p-7">
          <div className="flex items-center justify-between border-b border-[#eff0e8] pb-4"><div className="flex items-center gap-3"><Logo small /><div><p className="text-sm font-bold">Genie</p><p className="text-[11px] text-[#8b9086]">Your food companion</p></div></div><span className="rounded-full bg-[#f1f7e5] px-3 py-1 text-[10px] font-bold text-[#73983f]">ONLINE</span></div>
          <div className="mt-5 space-y-4">
            <div className="ml-auto max-w-[84%] rounded-2xl rounded-tr-sm bg-[#273329] p-4 text-sm leading-6 text-white">Show me a spicy vegetarian dish from a real menu.</div>
            <div className="max-w-[89%] rounded-2xl rounded-tl-sm bg-[#f3f4ed] p-4 text-sm leading-6 text-[#444c41]">I'll check the official menu for your profile, price and delivery time. You can review before I do anything else.</div>
            <div className="rounded-2xl border border-[#e8eadf] bg-white p-3.5">
              <div className="flex items-center gap-3"><div className="grid h-12 w-12 place-items-center rounded-xl bg-[#f5eddb] text-xl">🥘</div><div className="flex-1"><p className="text-sm font-bold">Mysore Masala Dosa</p><p className="text-xs text-[#888d82]">South Indian · spice 4/5</p></div><span className="text-sm font-extrabold">₹343</span></div>
              <div className="mt-3 flex items-center justify-between rounded-xl bg-[#f4f8e9] px-3 py-2.5 text-[11px] font-semibold text-[#69863d]"><span className="flex items-center gap-1.5"><ShieldCheck size={14} /> No allergens listed</span><span className="flex items-center gap-1"><Clock3 size={13} /> 10 min prep</span></div>
            </div>
            <div className="flex items-center justify-between rounded-2xl bg-[#f9f8f2] p-4"><div><p className="text-[11px] text-[#858a80]">Official dataset item · R001</p><p className="mt-0.5 text-lg font-black">₹343 <span className="text-xs font-medium text-[#858a80]">dish price</span></p></div><span className="rounded-full bg-[#c4ec67] px-4 py-2 text-xs font-extrabold">Your choice →</span></div>
          </div>
        </div>
        <div className="absolute -bottom-5 -left-3 flex items-center gap-2 rounded-2xl border border-[#edf0e5] bg-white px-4 py-3 shadow-lg"><span className="grid h-8 w-8 place-items-center rounded-xl bg-[#f1f7e5] text-[#6b8c3d]"><BadgeCheck size={18} /></span><span className="text-xs font-bold">Your choice, every time</span></div>
      </div>
    </section>
  </main>;
}

function AuthModal({ onClose, onAuth }) {
  const [mode, setMode] = useState("register");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({ email: "", password: "", diet: "veg", allergens: "", city: "Bengaluru", budget: "500" });
  const set = (key) => (event) => setForm((value) => ({ ...value, [key]: event.target.value }));
  async function submit(event) {
    event.preventDefault();
    setBusy(true); setError("");
    try {
      const profile = { diet: form.diet, allergens: form.allergens.split(",").map((x) => x.trim()).filter(Boolean), city: form.city, budget: Number(form.budget) };
      const data = await request(mode === "register" ? "/api/auth/register" : "/api/auth/login", {
        method: "POST",
        body: JSON.stringify(mode === "register" ? { ...profile, email: form.email, password: form.password } : { email: form.email, password: form.password }),
      });
      onAuth(data);
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  return <div className="fixed inset-0 z-50 grid place-items-center bg-[#172019]/55 p-4 backdrop-blur-sm" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
    <div className="w-full max-w-[460px] rounded-[28px] bg-[#fffefa] p-6 shadow-2xl sm:p-8">
      <div className="flex items-start justify-between"><div><Logo /><h2 className="mt-6 text-2xl font-black tracking-tight">{mode === "register" ? "Let's make it yours." : "Welcome back."}</h2><p className="mt-1 text-sm text-[#7d8378]">A few details help Genie find your kind of food.</p></div><button onClick={onClose} className="rounded-full p-2 text-[#797f73] hover:bg-[#f1f2eb]"><X size={19} /></button></div>
      <form className="mt-6 grid gap-4" onSubmit={submit}>
        <Field label="Email" type="email" autoComplete="email" required value={form.email} onChange={set("email")} placeholder="you@example.com" />
        <Field label="Password" type="password" autoComplete={mode === "register" ? "new-password" : "current-password"} minLength={mode === "register" ? 8 : undefined} required value={form.password} onChange={set("password")} placeholder="At least 8 characters" />
        {mode === "register" && <>
          <div className="grid grid-cols-2 gap-3">
            <label className="grid gap-1.5 text-xs font-semibold text-[#73796d]">Diet<select className="h-11 rounded-xl border border-[#e4e6dc] bg-white px-3 text-sm font-medium capitalize outline-none focus:border-[#9ac552]" value={form.diet} onChange={set("diet")}>{DIETS.map((diet) => <option key={diet} value={diet}>{diet}</option>)}</select></label>
            <label className="grid gap-1.5 text-xs font-semibold text-[#73796d]">City<select className="h-11 rounded-xl border border-[#e4e6dc] bg-white px-3 text-sm font-medium outline-none focus:border-[#9ac552]" value={form.city} onChange={set("city")}>{CITIES.map((city) => <option key={city}>{city}</option>)}</select></label>
          </div>
          <Field label="Allergens · comma separated" value={form.allergens} onChange={set("allergens")} placeholder="peanuts, sesame" />
          <Field label="Usual budget · ₹" type="number" min="1" value={form.budget} onChange={set("budget")} />
        </>}
        {error && <p role="alert" className="rounded-xl bg-red-50 px-3.5 py-3 text-sm text-red-700">{error}</p>}
        <PrimaryButton className="mt-1 w-full py-3.5" disabled={busy}>{busy ? <LoaderCircle size={16} className="animate-spin" /> : <>{mode === "register" ? "Create my account" : "Sign in"} <ArrowRight size={16} /></>}</PrimaryButton>
      </form>
      <p className="mt-5 text-center text-sm text-[#777d72]">{mode === "register" ? "Already have an account?" : "New to Twiggy Genie?"} <button className="font-bold text-[#5e7d34]" onClick={() => { setMode(mode === "register" ? "login" : "register"); setError(""); }}>{mode === "register" ? "Sign in" : "Create account"}</button></p>
      <p className="mt-5 flex items-center justify-center gap-1.5 text-[10px] text-[#989d93]"><LockKeyhole size={12} /> Your password is securely hashed. Your food preferences stay private.</p>
    </div>
  </div>;
}

function App() {
  const [session, setSession] = useState(() => {
    const token = localStorage.getItem("twiggy_token");
    const user = localStorage.getItem("twiggy_user");
    return token && user ? { token, user: JSON.parse(user) } : null;
  });
  const [showAuth, setShowAuth] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [profile, setProfile] = useState({ diet: "veg", allergens: [], city: "Bengaluru", budget: 500, address: "" });
  const [restaurants, setRestaurants] = useState([]);
  const [cart, setCart] = useState(null);
  const [chatMessages, setChatMessages] = useState([]);
  const [draft, setDraft] = useState("");
  const [conversationId, setConversationId] = useState(null);
  const [toolTrace, setToolTrace] = useState([]);
  const [restaurantsBusy, setRestaurantsBusy] = useState(false);
  const [chatBusy, setChatBusy] = useState(false);
  const [menuRestaurant, setMenuRestaurant] = useState(null);
  const [menuDishes, setMenuDishes] = useState([]);
  const [menuBusy, setMenuBusy] = useState(false);
  const [preview, setPreview] = useState(null);
  const [order, setOrder] = useState(null);
  const [toast, setToast] = useState("");
  const [searchText, setSearchText] = useState("");
  const [cuisine, setCuisine] = useState("");
  const [minRating, setMinRating] = useState("");
  const chatEnd = useRef(null);

  const headers = useMemo(() => ({ token: session?.token }), [session]);
  const loadRestaurants = useCallback(async () => {
    if (!session) return;
    setRestaurantsBusy(true);
    try {
      const query = new URLSearchParams();
      if (cuisine) query.set("cuisine", cuisine);
      if (minRating) query.set("min_rating", minRating);
      const data = await request(`/api/restaurants?${query}`, headers);
      setRestaurants(data.restaurants);
    } catch (err) { setToast(err.message); } finally { setRestaurantsBusy(false); }
  }, [session, headers, cuisine, minRating]);

  const loadCart = useCallback(async () => {
    if (!session) return;
    try { setCart(await request("/api/cart", headers)); } catch (err) { setToast(err.message); }
  }, [session, headers]);

  useEffect(() => {
    if (!session) return;
    request("/api/profile", headers).then((user) => {
      setProfile(user);
      loadRestaurants();
      loadCart();
    }).catch(() => logout());
  }, [session?.token]);

  useEffect(() => { chatEnd.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [chatMessages]);

  useEffect(() => {
    if (!order?.order_id || ["DELIVERED", "CANCELLED"].includes(order.status)) return;
    const timer = setInterval(async () => {
      try { setOrder(await request(`/api/orders/${order.order_id}`, headers)); } catch { /* order may finish while the panel updates */ }
    }, 3500);
    return () => clearInterval(timer);
  }, [order?.order_id, order?.status, headers]);

  function onAuth(data) {
    localStorage.setItem("twiggy_token", data.token);
    localStorage.setItem("twiggy_user", JSON.stringify(data.user));
    setSession({ token: data.token, user: data.user });
    setProfile(data.user);
    setShowAuth(false);
    setChatMessages([{ role: "assistant", text: `Hi ${data.user.email.split("@")[0]}! Tell me what you feel like eating. I'll check your ${data.user.diet} profile${data.user.allergens?.length ? ` and avoid ${data.user.allergens.join(", ")}` : ""}.` }]);
  }

  function logout() {
    localStorage.removeItem("twiggy_token"); localStorage.removeItem("twiggy_user");
    setSession(null); setRestaurants([]); setCart(null); setOrder(null); setConversationId(null); setChatMessages([]);
  }

  async function saveProfile(event) {
    event.preventDefault();
    try {
      const updated = await request("/api/profile", {
        ...headers,
        method: "PUT",
        body: JSON.stringify({ ...profile, allergens: Array.isArray(profile.allergens) ? profile.allergens : profile.allergens.split(",").map((x) => x.trim()).filter(Boolean) }),
      });
      setProfile(updated); setProfileOpen(false); loadRestaurants(); loadCart(); setToast("Your food profile was updated.");
    } catch (err) { setToast(err.message); }
  }

  async function openMenu(restaurant) {
    setMenuRestaurant(restaurant); setMenuBusy(true); setMenuDishes([]);
    try {
      const result = await request(`/api/restaurants/${restaurant.id}/menu`, headers);
      setMenuDishes(result.dishes);
    } catch (err) { setToast(err.message); } finally { setMenuBusy(false); }
  }

  async function addDish(dish) {
    try {
      const updated = await request("/api/cart/items", { ...headers, method: "POST", body: JSON.stringify({ dish_id: dish.id, quantity: 1 }) });
      setCart(updated); setToast(`${dish.name} added to your cart.`); setMenuRestaurant(null);
    } catch (err) { setToast(err.message); }
  }

  async function changeQuantity(item, delta) {
    try {
      const updated = await request(`/api/cart/items/${item.dish_id}`, { ...headers, method: "PATCH", body: JSON.stringify({ quantity: item.quantity + delta }) });
      setCart(updated);
    } catch (err) { setToast(err.message); }
  }

  async function makePreview() {
    try { setPreview(await request("/api/orders/preview", { ...headers, method: "POST" })); }
    catch (err) { setToast(err.message); }
  }

  async function placeOrder() {
    if (!preview) return;
    try {
      const placed = await request("/api/orders/place", { ...headers, method: "POST", body: JSON.stringify({ confirmation_id: preview.confirmation_id, user_confirmed: true }) });
      setOrder(placed); setPreview(null); setCart(await request("/api/cart", headers)); setToast("Order confirmed. Genie is tracking it for you.");
    } catch (err) { setToast(err.message); }
  }

  async function cancelOrder() {
    if (!order) return;
    try {
      const result = await request(`/api/orders/${order.order_id}/cancel`, { ...headers, method: "POST" });
      setOrder((value) => ({ ...value, ...result })); setToast("Your order was cancelled.");
    } catch (err) { setToast(err.message); }
  }

  async function sendMessage(event) {
    event?.preventDefault();
    const message = draft.trim();
    if (!message || chatBusy) return;
    setDraft("");
    setChatBusy(true);
    setChatMessages((list) => [...list, { role: "user", text: message }, { role: "assistant", text: "", loading: true }]);
    try {
      const response = await fetch(`${API}/api/agent/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${session.token}` },
        body: JSON.stringify({ message, conversation_id: conversationId }),
      });
      if (!response.ok || !response.body) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || `Chat request failed (${response.status})`);
      }
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let result = null;
      let streamedText = "";
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const frames = buffer.split("\n\n");
        buffer = frames.pop() || "";
        for (const frame of frames) {
          const eventName = frame.match(/^event:\s*(.+)$/m)?.[1];
          const dataText = frame.match(/^data:\s*(.+)$/m)?.[1];
          if (!dataText) continue;
          const payload = JSON.parse(dataText);
          if (eventName === "token") {
            streamedText += payload.text;
            setChatMessages((list) => list.map((item, index) => index === list.length - 1 ? { role: "assistant", text: streamedText, loading: false } : item));
          }
          if (eventName === "result") result = payload;
          if (eventName === "error") throw new Error(payload.detail);
        }
      }
      if (!result) throw new Error("The assistant returned no response. Please try again.");
      setConversationId(result.conversation_id);
      setToolTrace((old) => [...old, ...result.tool_trace]);
      setCart(result.cart);
      if (result.order) { setOrder(result.order); setPreview(null); }
      setChatMessages((list) => list.map((item, index) => index === list.length - 1 ? { role: "assistant", text: result.response } : item));
    } catch (err) {
      setChatMessages((list) => list.map((item, index) => index === list.length - 1 ? { role: "assistant", text: `I hit a snag: ${err.message}` } : item));
    } finally { setChatBusy(false); }
  }

  const visibleRestaurants = restaurants.filter((restaurant) => `${restaurant.name} ${restaurant.cuisine}`.toLowerCase().includes(searchText.toLowerCase()));
  const suggestions = ["Spicy vegetarian under ₹300", "Jain-friendly lunch", "Something mild, no peanuts"];

  if (!session) return <>
    <Landing onStart={() => setShowAuth(true)} />
    {showAuth && <AuthModal onClose={() => setShowAuth(false)} onAuth={onAuth} />}
  </>;

  return <div className="min-h-screen bg-[#f5f4ed]">
    <header className="sticky top-0 z-30 border-b border-[#e7e8df] bg-[#f8f7f1]/90 backdrop-blur-xl">
      <div className="mx-auto flex h-[68px] max-w-[1500px] items-center justify-between px-4 sm:px-7 lg:px-10">
        <Logo />
        <div className="hidden items-center gap-2 rounded-full bg-white px-3.5 py-2 text-xs font-semibold text-[#73796d] sm:flex"><MapPin size={14} className="text-[#819d53]" />{profile.city}<ChevronDown size={14} /></div>
        <div className="flex items-center gap-2">
          <button onClick={() => setProfileOpen(true)} className="flex items-center gap-2 rounded-full border border-[#e3e5db] bg-white px-3 py-2 text-xs font-bold capitalize hover:bg-[#f6f7f1]"><span className="grid h-6 w-6 place-items-center rounded-full bg-[#edf4df] text-[#64843a]"><Leaf size={13} /></span><span className="hidden sm:inline">{profile.diet}</span></button>
          <button onClick={logout} title="Sign out" className="rounded-full border border-[#e3e5db] bg-white p-2.5 text-[#777d72] hover:text-[#bd5747]"><LogOut size={15} /></button>
        </div>
      </div>
    </header>

    <main className="mx-auto max-w-[1500px] px-4 pb-10 pt-5 sm:px-7 lg:px-10">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div><p className="mb-1.5 flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-[.15em] text-[#83945e]"><Sparkles size={13} /> A better kind of hungry</p><h1 className="text-3xl font-black tracking-[-1.4px] sm:text-[38px]">Good afternoon, <span className="text-[#769544]">{profile.email?.split("@")[0] || "friend"}</span></h1><p className="mt-1 text-sm text-[#858b7f]">What are you craving today?</p></div>
        {order && <div className="flex items-center gap-2 rounded-full border border-[#dce8c9] bg-[#f2f8e6] px-4 py-2 text-xs font-bold text-[#587a2c]"><span className="h-2 w-2 animate-pulse rounded-full bg-[#8db943]" /> Order {order.status.replaceAll("_", " ").toLowerCase()}</div>}
      </div>

      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1.08fr)_minmax(390px,.92fr)]">
        <div className="space-y-5">
          <section className="overflow-hidden rounded-[26px] bg-[#263329] px-5 py-6 text-white sm:px-7">
            <div className="relative flex flex-wrap items-center justify-between gap-5">
              <div className="absolute -right-5 -top-20 h-48 w-48 rounded-full bg-[#51663d]/60 blur-3xl" />
              <div className="relative"><p className="flex items-center gap-1.5 text-xs font-semibold text-[#c2d8a3]"><Sparkles size={13} /> Your Genie, on the menu</p><h2 className="mt-2 max-w-md text-2xl font-extrabold tracking-[-.8px] sm:text-[28px]">Craving something good?</h2><p className="mt-2 text-sm text-[#c4cabe]">Tell me what matters. I'll do the checking.</p></div>
              <div className="relative flex flex-wrap gap-2">{suggestions.map((text) => <button key={text} onClick={() => setDraft(text)} className="rounded-full border border-white/15 bg-white/10 px-3.5 py-2 text-[11px] font-semibold text-[#e2e8d8] transition hover:bg-white/20">{text}</button>)}</div>
            </div>
          </section>

          <section className="rounded-[26px] border border-[#e6e7de] bg-[#fffefa] p-4 sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div><p className="flex items-center gap-2 text-sm font-extrabold"><Store size={16} className="text-[#819b50]" /> Around {profile.city}</p><p className="mt-1 text-xs text-[#898f84]">Restaurants matched to your food profile</p></div>
              <button onClick={() => loadRestaurants()} className="rounded-full border border-[#e5e7de] px-3 py-2 text-[11px] font-bold hover:bg-[#f5f6ef]">Refresh</button>
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              <div className="flex min-w-[180px] flex-1 items-center gap-2 rounded-xl border border-[#e6e8df] bg-[#fafaf6] px-3"><Search size={15} className="text-[#92978d]" /><input value={searchText} onChange={(e) => setSearchText(e.target.value)} placeholder="Search restaurants or cuisine" className="h-10 w-full bg-transparent text-xs outline-none placeholder:text-[#a0a49c]" /></div>
              <select value={cuisine} onChange={(e) => setCuisine(e.target.value)} className="h-10 rounded-xl border border-[#e6e8df] bg-[#fafaf6] px-3 text-xs font-semibold text-[#666d61] outline-none"><option value="">All cuisines</option>{[...new Set(restaurants.map((r) => r.cuisine))].sort().map((name) => <option key={name}>{name}</option>)}</select>
              <select value={minRating} onChange={(e) => setMinRating(e.target.value)} className="h-10 rounded-xl border border-[#e6e8df] bg-[#fafaf6] px-3 text-xs font-semibold text-[#666d61] outline-none"><option value="">Any rating</option><option value="4">4+ stars</option><option value="4.5">4.5+ stars</option></select>
            </div>
            {restaurantsBusy ? <div className="grid min-h-52 place-items-center text-[#85906f]"><LoaderCircle className="animate-spin" /></div> : visibleRestaurants.length === 0 ? <div className="grid min-h-52 place-items-center text-center"><div><CircleHelp size={25} className="mx-auto text-[#9eaa8b]" /><p className="mt-2 text-sm font-bold">No matches just yet</p><p className="mt-1 text-xs text-[#888e82]">Try a different search or ask Genie.</p></div></div> : <div className="mt-4 grid gap-3 sm:grid-cols-2">
              {visibleRestaurants.slice(0, 12).map((restaurant, index) => <button key={restaurant.id} onClick={() => restaurant.is_open && openMenu(restaurant)} disabled={!restaurant.is_open} className="group flex gap-3 rounded-2xl border border-[#ecece4] p-3 text-left transition hover:border-[#d3dfbd] hover:bg-[#fbfcf7] disabled:cursor-not-allowed disabled:opacity-60">
                <div className={`grid h-[66px] w-[66px] shrink-0 place-items-center rounded-[17px] text-2xl ${["bg-[#f3e8d4]", "bg-[#f0e5df]", "bg-[#e6edda]", "bg-[#e8e7f2]"][index % 4]}`}><span aria-hidden="true">{["🥘", "🍜", "🫓", "🍛"][index % 4]}</span></div>
                <div className="min-w-0 flex-1 pt-0.5"><div className="flex items-start justify-between gap-1"><p className="truncate text-sm font-extrabold">{restaurant.name}</p><span className="flex shrink-0 items-center gap-1 text-[11px] font-bold"><Star size={12} className="fill-[#eabf56] text-[#eabf56]" />{restaurant.rating.toFixed(1)}</span></div><p className="mt-1 truncate text-xs text-[#858b80]">{restaurant.cuisine} · ₹₹</p><div className="mt-2 flex items-center gap-2 text-[10px] font-semibold text-[#747c6d]"><span className="flex items-center gap-1"><Clock3 size={11} />{restaurant.eta_minutes} min</span><span>·</span><span>{restaurant.distance_km} km</span><span className="ml-auto text-[#6e8a43] opacity-0 transition group-hover:opacity-100">See menu <ChevronRight className="inline" size={12} /></span></div></div>
              </button>)}
            </div>}
          </section>
        </div>

        <div className="space-y-5 xl:sticky xl:top-[88px]">
          <section className="flex h-[530px] flex-col overflow-hidden rounded-[26px] border border-[#e5e7dd] bg-[#fffefa] shadow-[0_10px_45px_-35px_rgba(40,54,38,.3)]">
            <div className="flex items-center justify-between border-b border-[#eff0e9] px-5 py-4">
              <div className="flex items-center gap-3"><span className="grid h-10 w-10 place-items-center rounded-[14px] bg-[#edf5dc] text-[#6c8d3b]"><Bot size={21} /></span><div><h2 className="text-sm font-extrabold">Genie chat</h2><p className="mt-0.5 flex items-center gap-1 text-[10px] text-[#838a7e]"><span className="h-1.5 w-1.5 rounded-full bg-[#8dbb44]" /> Dietary checks always on</p></div></div>
              <button onClick={() => setToolTrace((items) => items.length ? [] : items)} className="flex items-center gap-1.5 rounded-full border border-[#e7e9e1] px-3 py-2 text-[10px] font-bold text-[#6f766b]"><ShieldCheck size={13} className="text-[#789b47]" /> {toolTrace.length} tool calls</button>
            </div>
            {toolTrace.length > 0 && <div className="max-h-28 overflow-auto border-b border-[#edf0e7] bg-[#f8faf3] px-5 py-2.5 chat-scroll">{toolTrace.slice(-4).map((entry, i) => <div key={`${entry.tool}-${i}`} className="flex items-start gap-2 py-1 text-[10px]"><span className="mt-0.5 text-[#779448]">↳</span><div><span className="font-bold text-[#60783c]">{entry.tool}</span><span className="ml-2 text-[#8b9187]">{entry.output?.error || (entry.output?.count !== undefined ? `${entry.output.count} restaurants` : "checked")}</span></div></div>)}</div>}
            <div className="chat-scroll flex-1 space-y-4 overflow-y-auto px-4 py-4 sm:px-5">
              {chatMessages.length === 0 && <div className="grid h-full place-items-center text-center"><div className="max-w-[240px]"><div className="mx-auto grid h-14 w-14 place-items-center rounded-[19px] bg-[#eff5e4] text-[#7c9a50]"><Sparkles size={24} /></div><p className="mt-4 text-sm font-extrabold">Your table is set.</p><p className="mt-1 text-xs leading-5 text-[#858b80]">Ask Genie to find a meal that fits just right.</p></div></div>}
              {chatMessages.map((message, index) => <div key={index} className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}>
                {message.role === "assistant" && <span className="mr-2 mt-1 grid h-7 w-7 shrink-0 place-items-center rounded-[10px] bg-[#eff4e5] text-[#789748]"><Sparkles size={14} /></span>}
                <div className={`max-w-[86%] whitespace-pre-wrap rounded-[18px] px-4 py-3 text-[13px] leading-[1.65] ${message.role === "user" ? "rounded-tr-sm bg-[#273329] text-white" : "rounded-tl-sm bg-[#f3f4ed] text-[#414940]"}`}>{message.loading ? <span className="flex gap-1.5 py-1"><i className="thinking-dot h-1.5 w-1.5 rounded-full bg-[#84945f]" /><i className="thinking-dot h-1.5 w-1.5 rounded-full bg-[#84945f]" /><i className="thinking-dot h-1.5 w-1.5 rounded-full bg-[#84945f]" /></span> : message.text}</div>
              </div>)}
              {order && <div className="ml-9 rounded-2xl border border-[#dce8ca] bg-[#f5f9ec] p-3.5"><p className="flex items-center gap-2 text-xs font-extrabold text-[#54762c]"><Check size={15} /> Order {order.status.replaceAll("_", " ").toLowerCase()}</p><p className="mt-1 text-[10px] text-[#79856e]">ID {order.order_id.slice(0, 8)} · ₹{order.total}</p></div>}
              <div ref={chatEnd} />
            </div>
            {chatMessages.length === 0 && <div className="flex flex-wrap gap-2 px-4 pb-2 sm:px-5">{suggestions.slice(0, 2).map((text) => <button key={text} onClick={() => setDraft(text)} className="rounded-full border border-[#e7e9df] px-3 py-1.5 text-[10px] font-semibold text-[#747b6e] hover:bg-[#f3f5eb]">{text}</button>)}</div>}
            <form onSubmit={sendMessage} className="flex items-center gap-2 border-t border-[#eff0e9] p-3.5 sm:p-4">
              <input value={draft} onChange={(e) => setDraft(e.target.value)} disabled={chatBusy} placeholder="Tell Genie what you're craving…" className="h-11 min-w-0 flex-1 rounded-full bg-[#f5f6f0] px-4 text-xs outline-none placeholder:text-[#969b91] focus:ring-2 focus:ring-[#dcedc5]" />
              <button type="submit" disabled={!draft.trim() || chatBusy} aria-label="Send message" className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-[#c4ec67] text-[#2d392d] transition hover:bg-[#b2dd4b] disabled:opacity-50">{chatBusy ? <LoaderCircle size={17} className="animate-spin" /> : <Send size={17} />}</button>
            </form>
          </section>

          <section className="rounded-[24px] border border-[#e5e7dd] bg-[#fffefa] p-5">
            <div className="flex items-center justify-between"><div className="flex items-center gap-2"><ShoppingBag size={16} className="text-[#799448]" /><h2 className="text-sm font-extrabold">Your cart</h2></div><span className="rounded-full bg-[#f0f3e8] px-2.5 py-1 text-[10px] font-bold text-[#75805f]">{cart?.items?.length || 0} items</span></div>
            {!cart?.items?.length ? <div className="py-6 text-center"><div className="mx-auto grid h-10 w-10 place-items-center rounded-full bg-[#f5f6ef] text-[#a2a795]"><ShoppingBag size={17} /></div><p className="mt-2 text-xs font-bold text-[#62695e]">Your cart is waiting</p><p className="mt-1 text-[10px] text-[#90958b]">Pick a dish or let Genie find one.</p></div> : <>
              <div className="mt-4 space-y-3">{cart.items.map((item) => <div key={item.dish_id} className="flex items-center gap-3"><div className="min-w-0 flex-1"><p className="truncate text-xs font-bold">{item.name}</p><p className="mt-0.5 text-[10px] text-[#858b80]">₹{item.unit_price} each</p></div><div className="flex items-center gap-2 rounded-full border border-[#e8eae1] px-1.5 py-1"><button onClick={() => changeQuantity(item, -1)} className="grid h-6 w-6 place-items-center rounded-full hover:bg-[#f1f3eb]"><Minus size={12} /></button><span className="w-3 text-center text-[11px] font-bold">{item.quantity}</span><button onClick={() => changeQuantity(item, 1)} className="grid h-6 w-6 place-items-center rounded-full hover:bg-[#f1f3eb]"><Plus size={12} /></button></div><span className="w-12 text-right text-xs font-extrabold">₹{item.line_total}</span></div>)}</div>
              <div className="mt-4 flex justify-between border-t border-dashed border-[#e3e6dc] pt-3 text-xs"><span className="text-[#82887c]">Subtotal</span><strong>₹{cart.subtotal}</strong></div>
              {!preview ? <PrimaryButton onClick={makePreview} className="mt-4 w-full py-3">Review your order <ArrowRight size={15} /></PrimaryButton> : <div className="mt-4 rounded-2xl border border-[#e1e9d2] bg-[#f7faef] p-3.5">
                <div className="flex items-center justify-between"><span className="text-xs font-bold">Delivery + fees</span><span className="text-xs">₹{preview.delivery_fee}</span></div>
                <div className="mt-2 flex items-end justify-between"><span className="text-xs text-[#78806f]">Total · {preview.eta_minutes} min delivery</span><strong className="text-lg">₹{preview.total}</strong></div>
                <p className="mt-2 text-[10px] leading-4 text-[#71805f]">{preview.requires_renewed_confirmation ? "Over ₹2,000: please review and explicitly confirm this total." : "This review expires in 5 minutes. Your order is not placed until you confirm."}</p>
                <PrimaryButton onClick={placeOrder} className="mt-3 w-full bg-[#759843] py-2.5 hover:bg-[#65833a]"><Check size={15} /> Yes, place my order</PrimaryButton>
                <button onClick={() => setPreview(null)} className="mt-2 w-full py-1 text-[10px] font-bold text-[#7e8579] hover:text-[#354034]">Not now</button>
              </div>}
            </>}
            {order && <div className="mt-4 border-t border-[#eff0e9] pt-4">
              <div className="flex items-start justify-between"><div><p className="text-xs font-extrabold">Order tracking</p><p className="mt-1 text-[10px] text-[#888e83]">{order.order_id.slice(0, 8)} · updates automatically</p></div>{["PLACED", "ACCEPTED"].includes(order.status) && <button onClick={cancelOrder} className="text-[10px] font-bold text-[#b05d4d] hover:underline">Cancel</button>}</div>
              <div className="mt-3 flex items-center">{ORDER_STEPS.map((step, index) => { const current = ORDER_STEPS.indexOf(order.status); const done = index <= current; return <div key={step} className="flex flex-1 items-center last:flex-none"><span className={`h-2.5 w-2.5 rounded-full ${done ? "bg-[#89ac4b]" : "bg-[#e2e5db]"}`} />{index < ORDER_STEPS.length - 1 && <span className={`h-[2px] flex-1 ${index < current ? "bg-[#a9c77a]" : "bg-[#e2e5db]"}`} />}</div>; })}</div>
              <div className="mt-2 flex justify-between text-[8px] font-semibold uppercase tracking-wide text-[#858b80]">{ORDER_STEPS.map((step) => <span key={step} className="max-w-[20%] text-center">{step.replaceAll("_", " ").replace("OUT FOR DELIVERY", "On the way")}</span>)}</div>
            </div>}
          </section>
        </div>
      </div>
    </main>

    {profileOpen && <div className="fixed inset-0 z-40 grid place-items-center bg-[#172019]/50 p-4 backdrop-blur-sm" onMouseDown={(e) => e.target === e.currentTarget && setProfileOpen(false)}><form onSubmit={saveProfile} className="w-full max-w-[440px] rounded-[26px] bg-[#fffefa] p-6 shadow-2xl sm:p-8"><div className="flex items-center justify-between"><div><h2 className="text-xl font-black">Your food profile</h2><p className="mt-1 text-xs text-[#858b80]">Genie checks every item against these rules.</p></div><button type="button" onClick={() => setProfileOpen(false)} className="rounded-full p-2 hover:bg-[#f1f2eb]"><X size={18} /></button></div><div className="mt-6 grid gap-4">
      <label className="grid gap-1.5 text-xs font-semibold text-[#73796d]">Diet<select value={profile.diet} onChange={(e) => setProfile({ ...profile, diet: e.target.value })} className="h-11 rounded-xl border border-[#e4e6dc] bg-white px-3 text-sm capitalize">{DIETS.map((diet) => <option key={diet}>{diet}</option>)}</select></label>
      <label className="grid gap-1.5 text-xs font-semibold text-[#73796d]">City<select value={profile.city} onChange={(e) => setProfile({ ...profile, city: e.target.value })} className="h-11 rounded-xl border border-[#e4e6dc] bg-white px-3 text-sm">{CITIES.map((city) => <option key={city}>{city}</option>)}</select></label>
      <Field label="Delivery address" value={profile.address || ""} onChange={(e) => setProfile({ ...profile, address: e.target.value })} placeholder="Area, street and flat number" />
      <Field label="Allergens · comma separated" value={Array.isArray(profile.allergens) ? profile.allergens.join(", ") : profile.allergens} onChange={(e) => setProfile({ ...profile, allergens: e.target.value })} placeholder="peanuts, sesame" />
      <Field label="Default budget · ₹" type="number" min="1" value={profile.budget} onChange={(e) => setProfile({ ...profile, budget: Number(e.target.value) })} />
      <PrimaryButton className="mt-1 w-full">Save food profile <Check size={15} /></PrimaryButton>
    </div></form></div>}

    {menuRestaurant && <div className="fixed inset-0 z-40 grid place-items-center bg-[#172019]/50 p-4 backdrop-blur-sm" onMouseDown={(e) => e.target === e.currentTarget && setMenuRestaurant(null)}><section className="max-h-[85vh] w-full max-w-[640px] overflow-hidden rounded-[26px] bg-[#fffefa] shadow-2xl"><div className="flex items-start justify-between border-b border-[#eff0e9] p-5 sm:p-6"><div><p className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-[#83945e]"><Utensils size={12} /> Official dataset menu</p><h2 className="mt-1 text-xl font-black">{menuRestaurant.name}</h2><p className="mt-1 text-xs text-[#858b80]">{menuRestaurant.cuisine} · {menuRestaurant.eta_minutes} min estimated delivery</p></div><button onClick={() => setMenuRestaurant(null)} className="rounded-full p-2 hover:bg-[#f1f2eb]"><X size={18} /></button></div><div className="chat-scroll max-h-[calc(85vh-105px)] overflow-y-auto p-4 sm:p-6">{menuBusy ? <div className="grid min-h-44 place-items-center"><LoaderCircle className="animate-spin text-[#84a74b]" /></div> : menuDishes.length === 0 ? <div className="py-10 text-center text-sm text-[#82897d]">No dishes meet your profile at this restaurant.</div> : <div className="grid gap-3 sm:grid-cols-2">{menuDishes.map((dish) => <article key={dish.id} className="rounded-2xl border border-[#e9ebe3] p-4"><div className="flex items-start justify-between gap-2"><div><h3 className="text-sm font-extrabold">{dish.name}</h3><div className="mt-1 flex flex-wrap items-center gap-2 text-[10px] text-[#82897c]"><span>{dish.veg_type}</span><span>·</span><span className="flex items-center gap-0.5"><Flame size={10} />{dish.spice_level}/5</span><span>·</span><span>{dish.prep_minutes} min prep</span></div></div><strong className="text-sm">₹{dish.price}</strong></div>{dish.jain_friendly && <span className="mt-2 inline-flex items-center gap-1 rounded-full bg-[#f0f6e5] px-2 py-1 text-[9px] font-bold text-[#63843a]"><Leaf size={10} /> Jain-friendly</span>}<div className="mt-3 flex items-center justify-between"><span className="text-[10px] text-[#8b9086]">{dish.allergens?.length ? `Contains ${dish.allergens.join(", ")}` : "No allergens listed"}</span><button onClick={() => addDish(dish)} className="flex items-center gap-1 rounded-full bg-[#edf4df] px-3 py-1.5 text-[10px] font-bold text-[#607e38] hover:bg-[#deedc6]"><Plus size={12} /> Add</button></div></article>)}</div>}</div></section></div>}

    {toast && <div role="status" className="fixed bottom-5 left-1/2 z-50 flex -translate-x-1/2 items-center gap-2 rounded-full bg-[#273329] px-4 py-3 text-xs font-semibold text-white shadow-xl"><Check size={14} className="text-[#c4ec67]" />{toast}<button onClick={() => setToast("")} className="ml-2 opacity-70 hover:opacity-100"><X size={13} /></button></div>}
  </div>;
}

export default App;
