---
name: smooth-scroll-motion
description: >-
  Use this skill whenever building, updating, or optimizing website scrolling,
  scroll-triggered animations, or page motion. Enforces natural smooth
  scrolling (Lenis or CSS scroll-behavior), lightweight IntersectionObserver
  scroll-reveal animations, and 60fps GPU-friendly performance with
  prefers-reduced-motion support.
---

# Smooth Scroll & Motion Standards

Apply these rules whenever implementing or refining scrolling behavior and scroll-triggered element animations on websites.

## 1. Smooth Scrolling

- **Primary (Momentum Smooth Scroll)**: Use **Lenis** (lightweight CDN for static HTML or `lenis` npm package for React/frameworks) to achieve natural, momentum-based smooth scrolling.
- **Lightweight Fallback**: For ultra-lightweight projects without JS dependencies, use `html { scroll-behavior: smooth; }` paired with `scroll-margin-top` matching the fixed navbar height on anchor targets.
- **Modal / Drawer Isolation**: Ensure smooth scroll never hijacks or blocks native scrolling inside modals, drawers, or scrollable panels (e.g., shopping cart drawers) by marking those containers with `data-lenis-prevent` (when using Lenis) and `overscroll-behavior: contain`.

```js
// Lenis setup (static HTML / JS)
const lenis = new Lenis({
  duration: 1.15,
  easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
  smoothWheel: true,
});

function raf(time) {
  lenis.raf(time);
  requestAnimationFrame(raf);
}
requestAnimationFrame(raf);
```

```html
<!-- Prevent Lenis from hijacking scroll inside modals/drawers -->
<div class="cart-drawer" data-lenis-prevent style="overscroll-behavior: contain;">
  ...
</div>
```

## 2. Scroll Reveal (`IntersectionObserver`)

- **Use `IntersectionObserver` API**: Never attach heavy `window.onscroll` listeners for reveal animations.
- **Fade-Up Entrance**: Animate elements from `opacity: 0; transform: translateY(20px);` to `opacity: 1; transform: translateY(0);` as they enter the viewport.
- **Staggered Grid/Card Reveals**: Apply sequential stagger delays (`60ms`–`100ms` per item) on card rows or grid items for an elegant wave effect.
- **Unobserve After Reveal**: Call `observer.unobserve(entry.target)` immediately after the element becomes visible so it does not re-trigger or waste resources.

```css
.reveal {
  opacity: 0;
  transform: translateY(20px);
  transition:
    opacity 0.6s cubic-bezier(0.22, 1, 0.36, 1),
    transform 0.6s cubic-bezier(0.22, 1, 0.36, 1);
}

.reveal.is-visible {
  opacity: 1;
  transform: translateY(0);
}
```

```js
const observer = new IntersectionObserver(
  (entries, obs) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add('is-visible');
      obs.unobserve(entry.target);
    });
  },
  { threshold: 0.12, rootMargin: '0px 0px -40px 0px' }
);

document.querySelectorAll('.reveal').forEach((el, index) => {
  // Optional stagger for sibling grid/card items (60ms - 100ms)
  if (el.dataset.stagger !== undefined) {
    el.style.transitionDelay = `${index * 80}ms`;
  }
  observer.observe(el);
});
```

## 3. 60fps Anti-Lag Performance & Accessibility

- **GPU-Only Properties**: Never animate layout-triggering properties (`top`, `left`, `margin`, `width`, `height`) during scroll. Animate only `transform` and `opacity`.
- **Avoid Heavy `backdrop-filter: blur()` on Scrolling Areas**: Do not apply large-area `backdrop-filter: blur()` on wide containers that scroll with the page, as it degrades frame rates on mid-range devices.
- **Respect Reduced Motion**: Always include `@media (prefers-reduced-motion: reduce)` to disable or minimize motion for users who prefer reduced motion.

```css
@media (prefers-reduced-motion: reduce) {
  html {
    scroll-behavior: auto;
  }

  .reveal,
  .reveal.is-visible {
    opacity: 1;
    transform: none;
    transition: none;
  }
}
```
