const API_BASE = "https://bloomika-flowers.onrender.com";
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
let products = [], cart = load("cart"), favs = load("favs"), page = "home", category = "همه", current = null, orders = [], ordersError = "";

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
const FORMS = ["دسته گل", "تک شاخه"];
let color = null;
const forms = (p, form) => (p.variants || []).filter(v => form === "همه" || v.label === form);
const has = (p, form) => form === "همه" ? !color || (p.colors || []).includes(color)
  : forms(p, form).some(v => !color || v.colors.some(c => c.key === color));
/* The photo of this form and color, or the product's main one */
const photoOf = (p, v, key) => v?.colors.find(c => c.key === key)?.image_url || p.image_url;
const card = (p, i) => {
  const v = forms(p, category).find(v => !color || v.colors.some(c => c.key === color)) || p.variants[0];
  const key = color || v?.colors[0]?.key || "neutral";
  return `<div class="card enter" data-tint="${key}" style="--i:${Math.min(i, 8)}" data-id="${p.id}" tabindex="0" role="button">
  <button class="heart ${favs.includes(p.id) ? "on" : ""}" aria-pressed="${favs.includes(p.id)}" data-fav="${p.id}" aria-label="علاقه‌مندی">${HEART}</button>
  ${media({ name: p.name, image_url: photoOf(p, v, key) })}<div>${esc(p.name)}</div><span class="price">${money(v?.price ?? p.price)}</span></div>`;
};

const empty = text => `<div class="empty"><p>${text}</p><button class="primary" data-go="home">دیدن گل‌ها</button></div>`;


function render() {
  document.querySelectorAll("nav button").forEach(b => b.classList.toggle("on", b.dataset.go === page));
  if (page === "cart") return renderCart();
  if (page === "account") return renderAccount();
  if (page === "favs") {
    const list = products.filter(p => favs.includes(p.id));
    view.innerHTML = `<h1>علاقه‌مندی‌ها</h1><div class="grid">${list.map(card).join("")}</div>${list.length ? "" : empty("اول یه چیزی لایک کن :)")}`;
    return;
  }
  const cats = ["همه", ...new Set([...FORMS, ...products.flatMap(p => (p.variants || []).map(v => v.label))])];
  const top = products.find(p => p.featured);
  view.innerHTML = `<div class="brand">
    <img class="brand-logo" src="assets/brand/bloomika-logo.svg" alt="Bloomika logo">
    <h1 class="brand-title">Bloomika</h1></div>
    <div class="chips">${cats.map(c => `<button class="chip ${c === category ? "on" : ""}" data-cat="${esc(c)}">${esc(c)}</button>`).join("")}</div>
    <div class="swatches">${[...new Set(products.flatMap(p => p.colors || []))].map(c => `<button class="${c === color ? "on" : ""}" data-color-filter="${c}" data-color="${c}" aria-label="${COLORS[c]}" aria-pressed="${c === color}"></button>`).join("")}</div>
    ${top ? `<button class="banner card" data-id="${top.id}"><span>پیشنهاد ما<h2>${esc(top.name)}</h2></span>${media(top)}</button>` : ""}
    <div class="grid">${products.filter(p => has(p, category)).map(card).join("")}</div>`;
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
const reduced = () => still;

/* Show the chosen form + color: swatches, price, photo and tint */
function paint(animate) {
  const { p, v } = current, open = v ? v.colors.map(c => c.key) : [];
  if (!open.includes(current.color)) current.color = open[0];
  detail.querySelectorAll(".sheet [data-color]").forEach(b => {
    b.disabled = !open.includes(b.dataset.color);
    b.classList.toggle("on", b.dataset.color === current.color);
  });
  $("#price", detail).textContent = money(v?.price ?? p.price);
  detail.dataset.tint = current.color || "neutral";
  const url = photoOf(p, v, current.color), img = $(".stage img", detail);
  const src = url ? API_BASE + url : "assets/brand/bloomika-logo.svg";
  if (img.getAttribute("src") === src) return;
  const swap = () => { img.src = src; img.classList.toggle("blank", !url); };
  if (!animate || reduced()) return swap();
  img.animate([{ opacity: 1 }, { opacity: 0 }], 160).finished.then(() => {
    swap();
    img.decode().catch(() => {}).then(() => img.animate([{ opacity: 0 }, { opacity: 1 }], 240));
  });
}

const STATUS = { pending_payment: "در انتظار پرداخت", pending_confirmation: "در حال بررسی پرداخت", confirmed: "در حال آماده‌سازی", rejected: "رسید رد شد", delivered: "تحویل شده" };
const unpaid = o => o.status === "pending_payment" || o.status === "rejected";
const linePhoto = x => media({ name: x.name, image_url: products.find(p => p.id === x.product_id)?.image_url });

/* Fill the detail page, stagger its parts, then grow it out of the tapped card */
function show(html, el) {
  detail.getAnimations().forEach(a => a.cancel());
  detail.innerHTML = html; origin = el;
  detail.querySelectorAll(".sheet > *").forEach((n, i) => { n.classList.add("enter"); n.style.setProperty("--i", i + 3); });
  detail.hidden = false; detail.scrollTop = 0;
  tg?.BackButton?.show();
  morph(true);
}

function open(p, el) {
  const variants = [...(p.variants || [])].sort((a, b) => FORMS.indexOf(a.label) - FORMS.indexOf(b.label));
  const v = variants.find(v => v.label === category) || variants.find(v => !color || v.colors.some(c => c.key === color)) || variants[0];
  current = { p: { ...p, variants }, v, color };
  show(`<div class="stage">${media(p)}</div><div class="sheet">
    <div class="title"><h1>${esc(p.name)}</h1><h2 id="price"></h2></div>
    ${variants.length ? `<div class="segment" style="--n:${variants.length};--at:${variants.indexOf(v)}">${variants.map(x => `<button class="${x === v ? "on" : ""}" data-variant="${x.id}">${esc(x.label)}</button>`).join("")}</div>` : ""}
    ${p.colors.length ? `<div>رنگ‌ها<div class="swatches">${p.colors.map(c => `<button data-color="${c}" aria-label="${COLORS[c]}"></button>`).join("")}</div></div>` : ""}
    <div class="about"><h2>توضیحات</h2><p class="clamp">${esc(p.description)}</p><button data-more hidden>بیشتر بخوانید</button></div>
    <button class="primary" data-add>افزودن به سبد</button><button data-close>بازگشت</button></div>`, el);
  paint(false);
  const text = $(".clamp", detail);
  $("[data-more]", detail).hidden = text.scrollHeight <= text.clientHeight + 1;
  /* the flower emerges from behind the card */
  if (!reduced()) $(".stage img", detail).animate([{ transform: "translateY(36px) scale(.94)", clipPath: "inset(0 0 24% 0)", opacity: .4 }, { transform: "none", clipPath: "inset(0 0 0 0)", opacity: 1 }], { duration: 1000, easing: "cubic-bezier(.2,.8,.2,1)" });
}

const orderCard = (o, i) => `<div class="order card enter" style="--i:${i}" data-order="${o.id}" tabindex="0" role="button">
  ${linePhoto(o.lines[0] || {})}<div><b>${o.lines.map(x => esc(x.name)).join("، ")}</b>
  <div>${money(o.total_price)}</div><span class="status">${STATUS[o.status] || esc(o.status)}</span></div>
  ${unpaid(o) ? `<button class="pay" data-pay="${o.id}">پرداخت</button>` : ""}</div>`;

const lines = o => o.lines.map(x => `<div class="order">${linePhoto(x)}<div><b>${esc(x.name)}</b>
  <div>${x.quantity.toLocaleString("fa-IR")} × ${money(x.unit_price)}</div></div></div>`).join("");

const sheet = (o, body) => `<div class="stage">${linePhoto(o.lines[0] || {})}</div><div class="sheet">
  <h1>سفارش #${o.id}</h1><span class="status">${STATUS[o.status] || esc(o.status)}</span>${lines(o)}
  <h2>جمع: ${money(o.total_price)}</h2>${body}<button data-close>بازگشت</button></div>`;

const showOrder = (o, el) => show(sheet(o, unpaid(o) ? `<button class="pay" data-pay="${o.id}">پرداخت</button>` : ""), el);

async function post(path) {
  const res = await fetch(API_BASE + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ init_data: tg?.initData || "" }) });
  if (!res.ok) throw res.status;
  return res.json();
}
async function loadOrders() {
  try { orders = await post("/orders/mine"); ordersError = ""; }
  catch (status) { ordersError = status === 401 ? "برای دیدن سفارش‌ها، فروشگاه را از داخل ربات باز کنید." : "سفارش‌ها بارگذاری نشد."; }
}
async function showPay(id, el) {
  try {
    await post(`/orders/${id}/pay`);
    const o = orders.find(x => x.id === id);
    show(sheet(o, `<p class="bank">${esc(o.card)}</p><p class="note">${esc(o.pay_text)}</p>`), el);
  } catch { tg?.showAlert?.("پرداخت باز نشد. دوباره تلاش کنید."); }
}

async function renderAccount() {
  const paint = body => { view.innerHTML = `<h1>سلام، ${esc(tg?.initDataUnsafe?.user?.first_name || "دوست عزیز")}!</h1><h2>آخرین سفارش</h2>${body}`; };
  paint('<div class="skeleton"></div>');
  await loadOrders();
  if (page === "account") paint(ordersError || (orders[0] ? orderCard(orders[0], 0) : "هنوز سفارشی ندارید."));
}
async function pastOrders() {
  await loadOrders();
  const box = $("#past");
  if (box) box.innerHTML = ordersError || (orders.length ? `<h2>سفارش‌های قبلی</h2>${orders.map(orderCard).join("")}` : "");
}

/* Back: shrink into the card it came from */
async function close() {
  detail.scrollTop = 0;
  await morph(false);
  if (page === "cart" || page === "account") render();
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
    <button class="primary">ثبت سفارش</button></form>`) + `<div id="past"></div>`;
  pastOrders();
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
    page = "account"; await renderAccount();
    showPay(order.order_id, null);
  } catch (status) {
    renderCart(status === 401 ? "فروشگاه را ببندید و دوباره از داخل ربات باز کنید."
      : status === 400 ? "یکی از گزینه‌ها دیگر موجود نیست. آن را از سبد حذف کنید."
      : "ثبت سفارش ناموفق بود. دوباره تلاش کنید.");
    $(".error").scrollIntoView({ block: "center" });
  }
});

addEventListener("click", e => {
  const t = e.target.closest("[data-fav],[data-go],[data-cat],[data-color-filter],[data-variant],[data-color],[data-more],[data-add],[data-close],[data-qty],[data-pay],[data-order],[data-id]");
  if (!t) return;
  const d = t.dataset;
  if (d.fav) { const id = +d.fav; favs = favs.includes(id) ? favs.filter(x => x !== id) : [...favs, id]; t.classList.toggle("on", favs.includes(id)); t.setAttribute("aria-pressed", favs.includes(id)); save(); if (page === "favs") render(); }
  else if (d.pay) showPay(+d.pay, t.closest(".card"));
  else if (d.order) showOrder(orders.find(o => o.id === +d.order), t);
  else if (d.go) { page = d.go; detail.hidden = true; tg?.BackButton?.hide(); render(); scrollTo(0, 0); }
  else if (d.cat) { category = d.cat; render(); }
  else if (d.colorFilter) { color = color === d.colorFilter ? null : d.colorFilter; render(); }
  else if (d.variant) {
    current.v = current.p.variants.find(v => v.id === +d.variant);
    detail.querySelectorAll("[data-variant]").forEach(b => b.classList.toggle("on", b === t));
    t.parentElement.style.setProperty("--at", current.p.variants.indexOf(current.v));
    paint(true);
  }
  else if (d.color) { current.color = d.color; paint(true); }
  else if ("more" in d) {
    const text = t.previousElementSibling, from = text.offsetHeight;
    text.classList.remove("clamp"); t.hidden = true;
    if (!reduced()) text.animate([{ height: `${from}px`, overflow: "hidden" }, { height: `${text.offsetHeight}px`, overflow: "hidden" }], 300);
  }
  else if ("add" in d) {
    const { p, v } = current, variant_id = v?.id ?? null;
    const colors = current.color ? [current.color] : [];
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
    // Fill in fields an older backend doesn't send, so one gap can't break the page
    products = (await res.json()).map(p => ({ ...p, colors: p.colors || [],
      variants: (p.variants || []).map(v => ({ ...v, colors: v.colors || (p.colors || []).map(key => ({ key })) })) }));
    // Drop removed items and refresh saved prices
    cart = cart.flatMap(c => {
      const p = products.find(x => x.id === c.id), v = p?.variants.find(x => x.id === c.variant_id);
      return p && (p.variants.length ? v : c.variant_id === null) ? [{ ...c, price: v?.price ?? p.price }] : [];
    });
    save(); badge(); render();
  } catch (error) { console.error(error); view.innerHTML = `<p>خطا در بارگذاری.</p><button class="primary" onclick="start()">تلاش دوباره</button>`; }
}
start();
