---
name: web-micro-interaction
description: >-
  Use this skill whenever adding or refining UI micro-interactions on websites,
  including tactile button hover/active feedback, card elevation on hover, and
  CSS skeleton shimmer loading states.
---

# Web Micro-Interaction Standards

Apply these rules whenever implementing interactive feedback for buttons, cards, and loading placeholders.

## 1. Button Animation

- **Smooth Tactile Transition**: Apply `transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);` to CTA, filter, cart, and WhatsApp buttons.
- **Hover State**: Lift subtly (`transform: translateY(-2px);`) with a matching soft glow (`box-shadow` tinted to the brand/button color).
- **Active Press State**: Give immediate tactile press feedback (`transform: scale(0.96);`) on `:active`.

```css
.btn-interactive {
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}

.btn-interactive:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 20px -4px rgba(0, 0, 0, 0.22);
}

.btn-interactive:active {
  transform: scale(0.96);
}
```

## 2. Card Hover Elevation

- **Catalog, Product, Service & Feature Cards**: Lift smoothly (`transform: translateY(-6px);`) with a deeper shadow on `:hover`, using GPU-friendly `transform` and `box-shadow` transitions.
- **Exclude Large Form/Panel Containers**: Never apply hover-lift motion to large form wrappers, calculators, or shopping cart drawers/panels.

```css
.card-interactive {
  transition:
    transform 0.28s cubic-bezier(0.4, 0, 0.2, 1),
    box-shadow 0.28s cubic-bezier(0.4, 0, 0.2, 1);
}

.card-interactive:hover {
  transform: translateY(-6px);
  box-shadow: 0 18px 36px -10px rgba(0, 0, 0, 0.16);
}
```

## 3. Skeleton Shimmer Loading States

- **No Plain "Loading..." Text**: Replace static `"Loading..."` text on image placeholders or filter transitions with an animated CSS `@keyframes shimmer` gradient.

```css
@keyframes shimmer {
  0% {
    background-position: -200% 0;
  }
  100% {
    background-position: 200% 0;
  }
}

.skeleton-shimmer {
  background: linear-gradient(
    90deg,
    rgba(255, 255, 255, 0.06) 25%,
    rgba(255, 255, 255, 0.16) 50%,
    rgba(255, 255, 255, 0.06) 75%
  );
  background-size: 200% 100%;
  animation: shimmer 1.4s infinite linear;
}
```

## 4. Accessibility

- Always respect `@media (prefers-reduced-motion: reduce)` by disabling hover transforms and shimmer animations when requested.
