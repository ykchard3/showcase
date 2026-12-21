/* ============================================================
   NESCAFÉ Ice Black — Scroll-Scrubbed Canvas Image Sequence
   120 WebP frames (848x480) • Progressive Preload • Lerp Smooth
   ============================================================ */

(() => {
  const FRAME_COUNT = 120;
  const FRAME_DIR = "frames";
  const LERP_FACTOR = 0.12;
  const EPSILON = 0.004;

  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const effectiveLerp = prefersReducedMotion ? 1 : LERP_FACTOR;

  const scrolly = document.getElementById("scrolly");
  const canvas = document.getElementById("sequenceCanvas");
  const progressFill = document.getElementById("progressFill");
  const beats = Array.from(document.querySelectorAll(".beat"));

  if (!scrolly || !canvas) return;

  const ctx = canvas.getContext("2d", { alpha: false });
  if (!ctx) return;

  const frames = new Array(FRAME_COUNT);
  const loaded = new Array(FRAME_COUNT).fill(false);

  let currentFrameFloat = 0;
  let targetFrameFloat = 0;
  let lastDrawnIndex = -1;
  let rafId = null;

  let viewW = 0;
  let viewH = 0;
  let dpr = 1;

  const getFrameSrc = (index) => {
    const num = String(index + 1).padStart(4, "0");
    return `${FRAME_DIR}/frame_${num}.webp`;
  };

  const clamp = (value, min = 0, max = 1) => Math.min(max, Math.max(min, value));

  const smoothstep = (edge0, edge1, x) => {
    const t = clamp((x - edge0) / (edge1 - edge0), 0, 1);
    return t * t * (3 - 2 * t);
  };

  // Compute opacity envelope for fade-in -> hold -> fade-out
  const beatOpacity = (progress, fadeInStart, fadeInEnd, fadeOutStart, fadeOutEnd) => {
    if (progress < fadeInStart || progress > fadeOutEnd) return 0;
    if (progress < fadeInEnd) return smoothstep(fadeInStart, fadeInEnd, progress);
    if (progress > fadeOutStart) return 1 - smoothstep(fadeOutStart, fadeOutEnd, progress);
    return 1;
  };

  const resizeCanvas = () => {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = canvas.getBoundingClientRect();
    viewW = Math.max(1, Math.round(rect.width || window.innerWidth));
    viewH = Math.max(1, Math.round(rect.height || window.innerHeight));

    canvas.width = Math.round(viewW * dpr);
    canvas.height = Math.round(viewH * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    // Force redraw on resize
    lastDrawnIndex = -1;
    drawFrame(Math.round(currentFrameFloat));
  };

  const findNearestLoadedFrame = (targetIdx) => {
    if (loaded[targetIdx]) return targetIdx;
    for (let offset = 1; offset < FRAME_COUNT; offset++) {
      const lower = targetIdx - offset;
      const upper = targetIdx + offset;
      if (lower >= 0 && loaded[lower]) return lower;
      if (upper < FRAME_COUNT && loaded[upper]) return upper;
    }
    return -1;
  };

  const drawFrame = (requestedIndex) => {
    const idx = clamp(Math.round(requestedIndex), 0, FRAME_COUNT - 1);
    const readyIdx = findNearestLoadedFrame(idx);
    if (readyIdx === -1) return;

    const img = frames[readyIdx];
    if (!img || !img.naturalWidth) return;

    // Avoid redundant repaint when same frame is already drawn
    if (readyIdx === lastDrawnIndex) return;
    lastDrawnIndex = readyIdx;

    // Fill seamless #09090B backdrop
    ctx.fillStyle = "#09090B";
    ctx.fillRect(0, 0, viewW, viewH);

    const imgRatio = img.naturalWidth / img.naturalHeight;
    const viewRatio = viewW / viewH;
    const isPortrait = viewW < viewH || viewRatio < 0.92;

    let drawW;
    let drawH;
    let drawX;
    let drawY;

    if (isPortrait) {
      // Contain on portrait/mobile so the can stays completely intact & centered
      if (viewRatio > imgRatio) {
        drawH = viewH;
        drawW = drawH * imgRatio;
      } else {
        drawW = viewW;
        drawH = drawW / imgRatio;
      }
      drawX = (viewW - drawW) / 2;
      // Nudge slightly upward on tall mobile screens to leave airy room for overlay text at bottom
      drawY = (viewH - drawH) * 0.42;
    } else {
      // Cover on desktop/landscape for full-bleed cinematic framing
      if (viewRatio > imgRatio) {
        drawW = viewW;
        drawH = drawW / imgRatio;
      } else {
        drawH = viewH;
        drawW = drawH * imgRatio;
      }
      drawX = (viewW - drawW) / 2;
      drawY = (viewH - drawH) / 2;
    }

    ctx.drawImage(img, drawX, drawY, drawW, drawH);
  };

  const updateOverlays = (progress) => {
    if (progressFill) {
      progressFill.style.transform = `scaleX(${progress.toFixed(4)})`;
    }

    // 0% – 15% Opening
    if (beats[0]) {
      const op = progress <= 0.08 ? 1 : 1 - smoothstep(0.08, 0.16, progress);
      const y = smoothstep(0.06, 0.16, progress) * -20;
      beats[0].style.opacity = op.toFixed(3);
      beats[0].style.transform = `translate3d(0, ${y.toFixed(2)}px, 0)`;
    }

    // 25% – 45% Step 1: Biji Kopi Pilihan
    if (beats[1]) {
      const op = beatOpacity(progress, 0.22, 0.28, 0.42, 0.48);
      const enter = 1 - smoothstep(0.22, 0.3, progress);
      const exit = smoothstep(0.42, 0.48, progress);
      const y = enter * 20 - exit * 16;
      beats[1].style.opacity = op.toFixed(3);
      beats[1].style.transform = `translate3d(0, ${y.toFixed(2)}px, 0)`;
    }

    // 52% – 72% Step 2: Sensasi Ice Black
    if (beats[2]) {
      const op = beatOpacity(progress, 0.5, 0.55, 0.69, 0.75);
      const enter = 1 - smoothstep(0.5, 0.57, progress);
      const exit = smoothstep(0.69, 0.75, progress);
      const y = enter * 20 - exit * 16;
      beats[2].style.opacity = op.toFixed(3);
      beats[2].style.transform = `translate3d(0, ${y.toFixed(2)}px, 0)`;
    }

    // 78% – 96% Step 3: Siap Kapan Saja
    if (beats[3]) {
      const op = beatOpacity(progress, 0.76, 0.81, 0.93, 0.99);
      const enter = 1 - smoothstep(0.76, 0.83, progress);
      const exit = smoothstep(0.93, 0.99, progress);
      const y = enter * 20 - exit * 16;
      beats[3].style.opacity = op.toFixed(3);
      beats[3].style.transform = `translate3d(0, ${y.toFixed(2)}px, 0)`;
    }
  };

  const getScrollProgress = () => {
    const rect = scrolly.getBoundingClientRect();
    const vh = window.innerHeight || document.documentElement.clientHeight;
    const totalScrollable = Math.max(1, rect.height - vh);
    return clamp(-rect.top / totalScrollable, 0, 1);
  };

  const tick = () => {
    const diff = targetFrameFloat - currentFrameFloat;
    if (effectiveLerp >= 1 || Math.abs(diff) < EPSILON) {
      currentFrameFloat = targetFrameFloat;
      rafId = null;
    } else {
      currentFrameFloat += diff * effectiveLerp;
      rafId = window.requestAnimationFrame(tick);
    }

    const smoothedProgress = currentFrameFloat / (FRAME_COUNT - 1);
    drawFrame(currentFrameFloat);
    updateOverlays(smoothedProgress);
  };

  const onScroll = () => {
    const progress = getScrollProgress();
    targetFrameFloat = progress * (FRAME_COUNT - 1);
    if (!rafId) {
      rafId = window.requestAnimationFrame(tick);
    }
  };

  // Smart progressive preload:
  // 1. Load frame 0 immediately for instant first paint
  // 2. Load evenly spaced key frames (every 6th) for quick scrubbing
  // 3. Fill remaining frames in small concurrent batches
  const loadFrame = (index) =>
    new Promise((resolve) => {
      if (frames[index]) {
        resolve(index);
        return;
      }
      const img = new Image();
      img.decoding = "async";
      img.onload = () => {
        loaded[index] = true;
        // If this loaded frame matches current target better, repaint cleanly
        if (Math.abs(index - Math.round(currentFrameFloat)) <= 2) {
          lastDrawnIndex = -1;
          drawFrame(currentFrameFloat);
        }
        resolve(index);
      };
      img.onerror = () => resolve(index);
      img.src = getFrameSrc(index);
      frames[index] = img;
    });

  const startPreload = async () => {
    // Immediate first frame
    await loadFrame(0);
    resizeCanvas();

    // Build priority order: every 6th frame first, then the rest sequentially
    const priority = [];
    const rest = [];
    for (let i = 1; i < FRAME_COUNT; i++) {
      if (i % 6 === 0) priority.push(i);
      else rest.push(i);
    }
    const queue = [...priority, ...rest];

    // Load in gentle concurrent batches of 6 so scrolling stays buttery smooth
    const BATCH_SIZE = 6;
    for (let i = 0; i < queue.length; i += BATCH_SIZE) {
      const batch = queue.slice(i, i + BATCH_SIZE);
      await Promise.all(batch.map(loadFrame));
    }
  };

  // Initialize
  resizeCanvas();
  window.addEventListener("resize", resizeCanvas, { passive: true });
  window.addEventListener("scroll", onScroll, { passive: true });

  // Sync initial scroll position if reloaded mid-page
  const initialProgress = getScrollProgress();
  currentFrameFloat = initialProgress * (FRAME_COUNT - 1);
  targetFrameFloat = currentFrameFloat;
  updateOverlays(initialProgress);

  startPreload();
})();
