// NESCAFÉ Ice Black Interactive Showcase Script
import { initCan3D } from "./can3d.js";

const FLAVOR_DATA = {
  roast: {
    badge: "KARAKTER UTAMA",
    title: "Intensitas Dark Roast",
    desc: "Biji kopi dipanggang hingga tingkat gelap yang terukur untuk mengunci karakter pahit-manis alami dan warna hitam pekat yang ikonik.",
    meters: { body: 85, chill: 92, aroma: 88, finish: 80 },
    notes: ["Dark Cocoa", "Toasted Caramel", "Crisp Roast"],
  },
  crisp: {
    badge: "COLD-READY FORMULA",
    title: "Sensasi Dingin Segar",
    desc: "Diracik khusus untuk suhu rendah sehingga rasa kopinya tetap tajam dan tidak terasa hambar meski disajikan bersama es batu penuh.",
    meters: { body: 78, chill: 96, aroma: 84, finish: 91 },
    notes: ["Mineral Ice", "Clean Espresso", "Cooling Finish"],
  },
  aroma: {
    badge: "AROMATIK PANGGANG",
    title: "Aroma Biji Panggang",
    desc: "Sentuhan wangi kopi panggang klasik yang hangat berpadu dengan sensasi dingin yang menyegarkan sejak tegukan pertama.",
    meters: { body: 83, chill: 87, aroma: 95, finish: 84 },
    notes: ["Roasted Bean", "Smoky Sweet", "Nutty Espresso"],
  },
  finish: {
    badge: "AFTERTASTE RINGAN",
    title: "Clean & Smooth Finish",
    desc: "Menghilangkan rasa berat di lidah sehingga cocok dinikmati kapan saja — baik saat kerja fokus maupun bersantai di sore hari.",
    meters: { body: 76, chill: 90, aroma: 85, finish: 94 },
    notes: ["Smooth Dark", "Light Body", "Zero Clutter"],
  },
};

const SERVING_MODES = {
  chilled: {
    temp: "4°C",
    time: "Dingin Kulkas • 2 Jam",
    tag: "PRAKTIS & CEPAT",
    title: "Buka & Teguk Langsung pada 4°C",
    desc: "Simpan kaleng di rak kulkas hingga embun dingin menyelimuti bodi kaleng. Anda akan mendapatkan rasa kopi hitam paling pekat tanpa pengenceran es.",
    moment: "Perjalanan & Sebelum Meeting",
    profile: "Pekat, Tajam, & Beraroma",
  },
  ontherocks: {
    temp: "2°C",
    time: "Gelas + Es Batu Penuh",
    tag: "GAYA KAFE",
    title: "Tuang di Atas Es Batu Kristal",
    desc: "Siapkan gelas tinggi berisi es batu, lalu tuang perlahan NESCAFÉ Ice Black. Es yang mencair perlahan menghasilkan sensasi ringan ala iced Americano.",
    moment: "Santai Sore & Teman Camilan",
    profile: "Ekstra Segar, Ringan, & Crisp",
  },
  focus: {
    temp: "3°C",
    time: "Chill + Tumbler Insulated",
    tag: "PRODUKTIVITAS",
    title: "Cold Focus Untuk Kerja Panjang",
    desc: "Tuang ke tumbler dingin agar suhu rendah bertahan lebih lama di meja kerja Anda. Menjaga konsentrasi tanpa perlu menyeduh ulang.",
    moment: "Deep Work, Ngoding, & Belajar",
    profile: "Stabil, Bersih, & Menyegarkan",
  },
};

// Navbar scroll state & mobile drawer
const navbar = document.getElementById("navbar");
const menuToggle = document.getElementById("menuToggle");
const mobileMenu = document.getElementById("mobileMenu");

window.addEventListener("scroll", () => {
  navbar.classList.toggle("is-scrolled", window.scrollY > 24);
});

menuToggle?.addEventListener("click", () => {
  mobileMenu.classList.toggle("is-open");
});

mobileMenu?.querySelectorAll("a").forEach((link) => {
  link.addEventListener("click", () => mobileMenu.classList.remove("is-open"));
});

// Initialize interactive 3D Can Viewer in Hero
initCan3D({
  mountEl: document.getElementById("can3dMount"),
  showcaseEl: document.getElementById("canShowcase"),
  fallbackImgEl: document.getElementById("canImg"),
  autoRotateBtn: document.getElementById("toggleAutoRotateBtn"),
  flipBackBtn: document.getElementById("flipBackBtn"),
  resetViewBtn: document.getElementById("resetViewBtn"),
});

// Ambient Coffee Bean & Ice Mist Canvas in Hero
const canvas = document.getElementById("coffeeCanvas");
if (canvas) {
  const ctx = canvas.getContext("2d");
  let particles = [];

  const resize = () => {
    canvas.width = canvas.offsetWidth;
    canvas.height = canvas.offsetHeight;
  };
  resize();
  window.addEventListener("resize", resize);

  for (let i = 0; i < 34; i++) {
    particles.push({
      x: Math.random() * canvas.width,
      y: Math.random() * canvas.height,
      r: 1.2 + Math.random() * 2.6,
      vx: (Math.random() - 0.5) * 0.28,
      vy: -0.15 - Math.random() * 0.35,
      isWarm: Math.random() > 0.35,
      alpha: 0.15 + Math.random() * 0.45,
    });
  }

  const animate = () => {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (const p of particles) {
      p.x += p.vx;
      p.y += p.vy;
      if (p.y < -10) {
        p.y = canvas.height + 10;
        p.x = Math.random() * canvas.width;
      }
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = p.isWarm
        ? `rgba(214, 152, 90, ${p.alpha})`
        : `rgba(219, 227, 236, ${p.alpha * 0.65})`;
      ctx.fill();
    }
    requestAnimationFrame(animate);
  };
  animate();
}

// Flavor Profile Tabs
const flavorTabs = document.querySelectorAll(".flavor-tab");
flavorTabs.forEach((tab) => {
  tab.addEventListener("click", () => {
    flavorTabs.forEach((t) => t.classList.remove("is-active"));
    tab.classList.add("is-active");
    const data = FLAVOR_DATA[tab.dataset.flavor];
    if (!data) return;

    document.getElementById("flavorBadge").textContent = data.badge;
    document.getElementById("flavorTitle").textContent = data.title;
    document.getElementById("flavorDesc").textContent = data.desc;

    document.getElementById("mBodyVal").textContent = `${data.meters.body}%`;
    document.getElementById("mBodyFill").style.width = `${data.meters.body}%`;

    document.getElementById("mChillVal").textContent = `${data.meters.chill}%`;
    document.getElementById("mChillFill").style.width = `${data.meters.chill}%`;

    document.getElementById("mAromaVal").textContent = `${data.meters.aroma}%`;
    document.getElementById("mAromaFill").style.width = `${data.meters.aroma}%`;

    document.getElementById("mFinishVal").textContent = `${data.meters.finish}%`;
    document.getElementById("mFinishFill").style.width = `${data.meters.finish}%`;

    const notesEl = document.getElementById("flavorNotes");
    notesEl.innerHTML = data.notes.map((n) => `<span class="chip">${n}</span>`).join("");
  });
});

// Serving Mode Switcher
const serveButtons = document.querySelectorAll(".serve-btn");
serveButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    serveButtons.forEach((b) => b.classList.remove("is-active"));
    btn.classList.add("is-active");
    const mode = SERVING_MODES[btn.dataset.serve];
    if (!mode) return;

    document.getElementById("serveTemp").textContent = mode.temp;
    document.getElementById("serveChillTime").textContent = mode.time;
    document.getElementById("serveTag").textContent = mode.tag;
    document.getElementById("serveTitle").textContent = mode.title;
    document.getElementById("serveDesc").textContent = mode.desc;
    document.getElementById("serveMoment").textContent = mode.moment;
    document.getElementById("serveProfile").textContent = mode.profile;
  });
});

// FAQ Accordion
document.querySelectorAll(".faq-question").forEach((btn) => {
  btn.addEventListener("click", () => {
    const item = btn.closest(".faq-item");
    const wasOpen = item.classList.contains("is-open");
    document.querySelectorAll(".faq-item").forEach((i) => i.classList.remove("is-open"));
    if (!wasOpen) item.classList.add("is-open");
  });
});

// Cart Drawer & Toast
const cart = new Map();
const cartDrawer = document.getElementById("cartDrawer");
const drawerBackdrop = document.getElementById("drawerBackdrop");
const cartCountEl = document.getElementById("cartCount");
const cartItemsEl = document.getElementById("cartItems");
const cartTotalEl = document.getElementById("cartTotal");
const checkoutBtn = document.getElementById("checkoutBtn");
const toastEl = document.getElementById("toast");

const formatRupiah = (n) => "Rp " + n.toLocaleString("id-ID");

let toastTimer;
const showToast = (msg) => {
  toastEl.textContent = msg;
  toastEl.classList.add("is-visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.remove("is-visible"), 2600);
};

const openCart = () => {
  cartDrawer.classList.add("is-open");
  drawerBackdrop.classList.add("is-open");
};

const closeCart = () => {
  cartDrawer.classList.remove("is-open");
  drawerBackdrop.classList.remove("is-open");
};

document.getElementById("openCartBtn")?.addEventListener("click", openCart);
document.getElementById("closeCartBtn")?.addEventListener("click", closeCart);
drawerBackdrop?.addEventListener("click", closeCart);

const renderCart = () => {
  let totalCount = 0;
  let totalPrice = 0;

  if (cart.size === 0) {
    cartItemsEl.innerHTML = `<p class="cart-empty">Keranjang masih kosong. Pilih paket favorit Anda!</p>`;
    cartCountEl.textContent = "0";
    cartTotalEl.textContent = "Rp 0";
    checkoutBtn.disabled = true;
    return;
  }

  let html = "";
  cart.forEach((item) => {
    totalCount += item.qty;
    totalPrice += item.price * item.qty;
    html += `
      <div class="cart-item">
        <div>
          <h4>${item.name}</h4>
          <small>${formatRupiah(item.price)} × ${item.qty}</small>
        </div>
        <div class="qty-controls">
          <button class="qty-btn" data-action="dec" data-id="${item.id}" aria-label="Kurangi">−</button>
          <span>${item.qty}</span>
          <button class="qty-btn" data-action="inc" data-id="${item.id}" aria-label="Tambah">+</button>
        </div>
      </div>
    `;
  });

  cartItemsEl.innerHTML = html;
  cartCountEl.textContent = String(totalCount);
  cartTotalEl.textContent = formatRupiah(totalPrice);
  checkoutBtn.disabled = false;
};

document.querySelectorAll(".add-to-cart").forEach((btn) => {
  btn.addEventListener("click", () => {
    const { id, name, price } = btn.dataset;
    const numericPrice = Number(price);
    const existing = cart.get(id);
    if (existing) {
      existing.qty += 1;
    } else {
      cart.set(id, { id, name, price: numericPrice, qty: 1 });
    }
    renderCart();
    showToast(`Ditambahkan: ${name}`);
  });
});

cartItemsEl?.addEventListener("click", (e) => {
  const btn = e.target.closest(".qty-btn");
  if (!btn) return;
  const { action, id } = btn.dataset;
  const item = cart.get(id);
  if (!item) return;

  if (action === "inc") item.qty += 1;
  if (action === "dec") {
    item.qty -= 1;
    if (item.qty <= 0) cart.delete(id);
  }
  renderCart();
});

checkoutBtn?.addEventListener("click", () => {
  showToast("Simulasi pesanan berhasil! Terima kasih sudah mencoba showcase NESCAFÉ Ice Black.");
  cart.clear();
  renderCart();
  closeCart();
});

// Smooth Scroll (Lenis) & Scroll Reveal Observer
const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

let lenis = null;
if (!prefersReducedMotion && typeof window.Lenis !== "undefined") {
  lenis = new window.Lenis({
    duration: 1.15,
    easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
    smoothWheel: true,
  });

  function raf(time) {
    lenis.raf(time);
    requestAnimationFrame(raf);
  }
  requestAnimationFrame(raf);

  document.querySelectorAll('a[href^="#"]').forEach((anchor) => {
    anchor.addEventListener("click", (e) => {
      const href = anchor.getAttribute("href");
      if (!href || href === "#") return;
      const target = document.querySelector(href);
      if (target) {
        e.preventDefault();
        lenis.scrollTo(target, { offset: -74 });
      }
    });
  });
}

const revealEls = document.querySelectorAll("[data-reveal]");
if (prefersReducedMotion || !("IntersectionObserver" in window)) {
  revealEls.forEach((el) => el.classList.add("is-visible"));
} else {
  const revealObserver = new IntersectionObserver(
    (entries, obs) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-visible");
        obs.unobserve(entry.target);
      });
    },
    { threshold: 0.12, rootMargin: "0px 0px -40px 0px" }
  );

  revealEls.forEach((el) => {
    if (el.dataset.stagger !== undefined) {
      el.style.transitionDelay = `${Number(el.dataset.stagger) * 70}ms`;
    }
    revealObserver.observe(el);
  });
}
