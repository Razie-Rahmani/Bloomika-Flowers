const API_BASE = "https://bloomika-flowers.onrender.com";
const CARD = "6219-8614-0494-6666 — ملیکا عبیدانی";
const tg = window.Telegram?.WebApp;
tg?.ready(); tg?.expand();
const bg = getComputedStyle(document.documentElement).getPropertyValue("--bg").trim();
try { tg?.setHeaderColor(bg); tg?.setBackgroundColor(bg); } catch {}

const $ = (s, el = document) => el.querySelector(s);
const view = $("#view"), detail = $("#detail");
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const money = n => `${n.toLocaleString("fa-IR")} تومان`;
const load = k => { try { return JSON.parse(localStorage.getItem(k)) || []; } catch { return []; } };
const save = () => { try { localStorage.setItem("cart", JSON.stringify(cart)); localStorage.setItem("favs", JSON.stringify(favs)); } catch {} };
let products = [], cart = load("cart"), favs = load("favs"), page = "home", category = "همه", current = null;

/* Press to 94%, spring back on release */
let pressed = null;
addEventListener("pointerdown", e => {
  pressed = e.target.closest("button, .card");
  if (!pressed) return;
  pressed.style.transition = "scale 90ms ease-out";
  pressed.style.scale = ".94";
});
for (const type of ["pointerup", "pointercancel"]) addEventListener(type, () => {
  if (!pressed) return;
  pressed.style.transition = "scale 420ms cubic-bezier(.3, 2.2, .4, 1)";
  pressed.style.scale = "1";
  if (type === "pointerup") tg?.HapticFeedback?.impactOccurred("light");
  pressed = null;
});

const HEART = `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20S4 15 4 9a4 4 0 0 1 8-1 4 4 0 0 1 8 1c0 6-8 11-8 11Z"/></svg>`;
const media = p => `<span class="photo">${p.image_url ? `<img src="${esc(API_BASE + p.image_url)}" alt="${esc(p.name)}" loading="lazy">` : `<img class="blank" src="assets/brand/bloomika-logo.svg" alt="">`}</span>`;
const card = (p, i) => `<div class="card enter" style="animation-delay:${Math.min(i, 5) * 40}ms" data-id="${p.id}" tabindex="0" role="button">
  <button class="heart ${favs.includes(p.id) ? "on" : ""}" aria-pressed="${favs.includes(p.id)}" data-fav="${p.id}" aria-label="علاقه‌مندی">${HEART}</button>
  ${media(p)}<div>${esc(p.name)}</div><span class="price">${money(p.price)}</span></div>`;

const empty = text => `<div class="empty"><p>${text}</p><button class="primary" data-go="home">دیدن گل‌ها</button></div>`;

function render() {
  document.querySelectorAll("nav button").forEach(b => b.classList.toggle("on", b.dataset.go === page));
  if (page === "cart") return renderCart();
  if (page === "favs") {
    const list = products.filter(p => favs.includes(p.id));
    view.innerHTML = `<h1>علاقه‌مندی‌ها</h1><div class="grid">${list.map(card).join("") || ""}</div>${list.length ? "" : empty("اول یه چیزی لایک کن :)")}`;
    return;
  }
  const cats = ["همه", ...new Set(products.map(p => p.category))];
  const top = products.find(p => p.featured);
  view.innerHTML = `<div class="brand">
    <img class="brand-logo" src="assets/brand/bloomika-logo.svg" alt="Bloomika logo">
    <h1 class="brand-title">Bloomika</h1></div>
    <div class="chips">${cats.map(c => `<button class="chip ${c === category ? "on" : ""}" data-cat="${esc(c)}">${esc(c)}</button>`).join("")}</div>
    ${top ? `<button class="banner card" data-id="${top.id}"><span>پیشنهاد ما<h2>${esc(top.name)}</h2></span>${media(top)}</button>` : ""}
    <div class="grid">${products.filter(p => category === "همه" || p.category === category).map(card).join("")}</div>`;
}

/* The card grows into the detail page while its photo travels with it */
let origin = null;
function morph(opening) {
  if (still || !origin?.isConnected) return Promise.resolve();
  const c = origin.getBoundingClientRect(), from = $(".photo", origin).getBoundingClientRect();
  const photo = $(".photo", detail), to = photo.getBoundingClientRect();
  const opts = { duration: 320, easing: "cubic-bezier(.2,.8,.2,1)", direction: opening ? "normal" : "reverse", fill: "both" };
  photo.style.transformOrigin = "top left";
  const a = photo.animate([{ transform: `translate(${from.x - to.x}px, ${from.y - to.y}px) scale(${from.width / to.width})` }, { transform: "none" }], opts);
  const b = detail.animate([{ clipPath: `inset(${c.top}px ${innerWidth - c.right}px ${innerHeight - c.bottom}px ${c.left}px round 20px)` }, { clipPath: "inset(0 round 0)" }], opts);
  return Promise.all([a.finished, b.finished]).then(() => { if (opening) { a.cancel(); b.cancel(); } });
}

const COLORS = { red: "قرمز", pink: "صورتی", white: "سفید", yellow: "زرد", blue: "آبی", purple: "بنفش", mixed: "ترکیبی" };
const isSingle = v => v?.label === "تک شاخه";

/* One color for a single flower; several for a bouquet; "mixed" stands alone */
function pickColor(key) {
  const has = current.colors.includes(key);
  if (key === "mixed" || isSingle(current.v)) current.colors = [key];
  else current.colors = has ? current.colors.filter(c => c !== key) : [...current.colors.filter(c => c !== "mixed"), key];
  if (!current.colors.length) current.colors = [key];
  paintColors();
}
function paintColors() {
  detail.querySelectorAll("[data-color]").forEach(b => b.classList.toggle("on", current.colors.includes(b.dataset.color)));
  detail.dataset.tint = current.colors.length > 1 ? "mixed" : current.colors[0] || "neutral";
}

function open(p, el) {
  current = { p, v: p.variants[0], colors: p.colors.slice(0, 1) }; origin = el;
  detail.innerHTML = `<div class="stage">${media(p)}</div><div class="sheet">
    <h1>${esc(p.name)}</h1><span>${esc(p.category)}</span><p>${esc(p.description)}</p>
    <div class="chips">${p.variants.map((v, i) => `<button class="chip ${i ? "" : "on"}" data-variant="${v.id}">${esc(v.label)}</button>`).join("")}</div>
    <div class="chips">${p.colors.map(c => `<button class="chip" data-color="${c}">${COLORS[c]}</button>`).join("")}</div>
    <h2 id="price">${money(current.v?.price ?? p.price)}</h2>
    <button class="primary" data-add>افزودن به سبد</button><button data-close>بازگشت</button></div>`;
  detail.getAnimations().forEach(a => a.cancel());
  detail.hidden = false; detail.scrollTop = 0;
  tg?.BackButton?.show();
  paintColors();
  morph(true);
}
async function close() {
  detail.scrollTop = 0;
  await morph(false);
  detail.hidden = true; tg?.BackButton?.hide();
}
tg?.BackButton?.onClick(close);

const draft = {};
const field = (name, label, attrs) => `<label>${label}<input name="${name}" value="${esc(draft[name])}" required ${attrs}></label>`;
addEventListener("input", e => { if (e.target.name) draft[e.target.name] = e.target.value; });
const badge = () => { $('nav [data-go="cart"]').dataset.count = cart.reduce((s, c) => s + c.qty, 0) || ""; };

function renderCart(error = "") {
  badge();
  const total = cart.reduce((s, c) => s + c.price * c.qty, 0);
  view.innerHTML = `<h1>سبد خرید</h1>` + (!cart.length ? empty("سبد خرید خالی است.") :
    cart.map((c, i) => `<div class="row"><span>${esc(c.name)}<br>${money(c.price)}</span><span><button data-qty="${i}:1" aria-label="بیشتر">+</button>${c.qty.toLocaleString("fa-IR")}<button data-qty="${i}:-1" aria-label="کمتر">−</button></span></div>`).join("") +
    `<h2>جمع: ${money(total)}</h2><p class="error" role="alert">${esc(error)}</p><form>
    ${field("customer_name", "نام و نام خانوادگی", 'maxlength="100" autocomplete="name"')}
    ${field("address", "آدرس", 'maxlength="500" autocomplete="street-address"')}
    ${field("postal_code", "کد پستی", 'maxlength="20" inputmode="numeric" autocomplete="postal-code"')}
    ${field("phone_number", "شماره تماس", 'type="tel" minlength="5" maxlength="20" autocomplete="tel"')}
    <button class="primary">ثبت سفارش</button></form>`);
}

view.addEventListener("submit", async e => {
  e.preventDefault();
  const button = $("button.primary", e.target); button.disabled = true; button.textContent = "در حال ثبت…";
  try {
    const res = await fetch(`${API_BASE}/orders/`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...Object.fromEntries(new FormData(e.target)), init_data: tg?.initData || "",
        items: cart.map(c => ({ id: c.id, variant_id: c.variant_id, colors: c.colors || [], quantity: c.qty })) })
    });
    if (!res.ok) throw res.status;
    const order = await res.json();
    cart = []; save(); badge(); scrollTo(0, 0);
    view.innerHTML = `<h1>سفارش #${esc(order.order_id)} ثبت شد</h1><p>مبلغ: ${money(order.total_price)}</p><p>${CARD}</p><p>تصویر رسید را در چت ربات ارسال کنید.</p>`;
  } catch (status) {
    renderCart(status === 401 ? "فروشگاه را ببندید و دوباره از داخل ربات باز کنید."
      : status === 400 ? "یکی از گزینه‌ها دیگر موجود نیست. آن را از سبد حذف کنید."
      : "ثبت سفارش ناموفق بود. دوباره تلاش کنید.");
    $(".error").scrollIntoView({ block: "center" });
  }
});

addEventListener("click", e => {
  const t = e.target.closest("[data-fav],[data-go],[data-cat],[data-variant],[data-color],[data-add],[data-close],[data-qty],[data-id]");
  if (!t) return;
  const d = t.dataset;
  if (d.fav) { const id = +d.fav; favs = favs.includes(id) ? favs.filter(x => x !== id) : [...favs, id]; t.classList.toggle("on", favs.includes(id)); t.setAttribute("aria-pressed", favs.includes(id)); save(); if (page === "favs") render(); }
  else if (d.go) { page = d.go; detail.hidden = true; tg?.BackButton?.hide(); render(); scrollTo(0, 0); }
  else if (d.cat) { category = d.cat; render(); }
  else if (d.variant) {
    current.v = current.p.variants.find(v => v.id === +d.variant);
    detail.querySelectorAll("[data-variant]").forEach(b => b.classList.toggle("on", b === t));
    if (isSingle(current.v)) current.colors = current.colors.slice(0, 1);
    paintColors();
    $("#price").textContent = money(current.v.price);
  }
  else if (d.color) pickColor(d.color);
  else if ("add" in d) {
    const { p, v } = current, variant_id = v?.id ?? null;
    const colors = [...current.colors].sort();
    const found = cart.find(c => c.id === p.id && c.variant_id === variant_id && String(c.colors) === String(colors));
    if (found) found.qty = Math.min(found.qty + 1, 99);
    else cart.push({ id: p.id, variant_id, colors, name: [p.name, v?.label, colors.map(c => COLORS[c]).join("، ")].filter(Boolean).join(" - "), price: v?.price ?? p.price, qty: 1 });
    save(); badge(); t.textContent = "اضافه شد"; setTimeout(() => { t.textContent = "افزودن به سبد"; }, 1400);
    tg?.HapticFeedback?.notificationOccurred("success");
  }
  else if ("close" in d) close();
  else if (d.qty) { const [i, n] = d.qty.split(":").map(Number); cart[i].qty = Math.min(cart[i].qty + n, 99); if (cart[i].qty < 1) cart.splice(i, 1); save(); renderCart(); }
  else if (d.id) open(products.find(p => p.id === +d.id), t);
});
addEventListener("keydown", e => { if ((e.key === "Enter" || e.key === " ") && e.target.matches("div.card")) { e.preventDefault(); e.target.click(); }
  if (e.key === "Escape" && !detail.hidden) close(); });

async function start() {
  view.innerHTML = `<div class="grid">${'<div class="skeleton"></div>'.repeat(4)}</div>`;
  try {
    const res = await fetch(`${API_BASE}/products`);
    if (!res.ok) throw new Error(res.status);
    products = await res.json();
    // Drop removed items and refresh saved prices
    cart = cart.flatMap(c => {
      const p = products.find(x => x.id === c.id), v = p?.variants.find(x => x.id === c.variant_id);
      return p && (p.variants.length ? v : c.variant_id === null) ? [{ ...c, price: v?.price ?? p.price }] : [];
    });
    save(); badge(); render();
  } catch { view.innerHTML = `<p>خطا در بارگذاری.</p><button class="primary" onclick="start()">تلاش دوباره</button>`; }
}
start();
