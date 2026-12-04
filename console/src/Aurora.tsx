import { useEffect, useRef } from "react";

/**
 * The marked backdrop every piece of glass bends: a slow aurora painted on a
 * same-origin canvas, so no image or font is ever fetched from a third party.
 */
export default function Aurora() {
  const ref = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const context = canvas.getContext("2d");
    if (!context) return;

    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    const paint = (time: number) => {
      const width = canvas.clientWidth || window.innerWidth;
      const height = canvas.clientHeight || window.innerHeight;
      const ratio = Math.min(window.devicePixelRatio || 1, 2);
      if (canvas.width !== Math.floor(width * ratio) || canvas.height !== Math.floor(height * ratio)) {
        canvas.width = Math.floor(width * ratio);
        canvas.height = Math.floor(height * ratio);
      }
      context.setTransform(ratio, 0, 0, ratio, 0, 0);

      const base = context.createLinearGradient(0, 0, width, height);
      base.addColorStop(0, "#050810");
      base.addColorStop(0.55, "#070d18");
      base.addColorStop(1, "#04060c");
      context.fillStyle = base;
      context.fillRect(0, 0, width, height);

      const blob = (x: number, y: number, radius: number, colour: string, alpha: number) => {
        const gradient = context.createRadialGradient(x, y, 0, x, y, radius);
        gradient.addColorStop(0, colour.replace("ALPHA", String(alpha)));
        gradient.addColorStop(1, colour.replace("ALPHA", "0"));
        context.fillStyle = gradient;
        context.fillRect(x - radius, y - radius, radius * 2, radius * 2);
      };

      const drift = reduceMotion ? 0 : time / 1000;
      const span = Math.max(width, height);
      blob(
        width * 0.18 + Math.sin(drift * 0.11) * width * 0.06,
        height * 0.22 + Math.cos(drift * 0.09) * height * 0.05,
        span * 0.55,
        "rgba(34, 214, 184, ALPHA)",
        0.30,
      );
      blob(
        width * 0.82 + Math.cos(drift * 0.08) * width * 0.07,
        height * 0.30 + Math.sin(drift * 0.12) * height * 0.06,
        span * 0.52,
        "rgba(88, 118, 255, ALPHA)",
        0.30,
      );
      blob(
        width * 0.55 + Math.sin(drift * 0.07 + 1.7) * width * 0.09,
        height * 0.85 + Math.cos(drift * 0.1) * height * 0.04,
        span * 0.60,
        "rgba(186, 79, 255, ALPHA)",
        0.20,
      );
      blob(
        width * 0.45,
        height * 0.55,
        span * 0.42,
        "rgba(20, 230, 170, ALPHA)",
        0.08,
      );

      const vignette = context.createRadialGradient(
        width / 2, height / 2, Math.min(width, height) * 0.25,
        width / 2, height / 2, Math.max(width, height) * 0.75,
      );
      vignette.addColorStop(0, "rgba(0,0,0,0)");
      vignette.addColorStop(1, "rgba(0,0,0,0.55)");
      context.fillStyle = vignette;
      context.fillRect(0, 0, width, height);
    };

    let frame = 0;
    let raf = 0;
    const loop = (time: number) => {
      if (reduceMotion && frame > 0) return;
      paint(time);
      frame += 1;
      if (!reduceMotion) raf = window.requestAnimationFrame(loop);
    };
    raf = window.requestAnimationFrame(loop);

    return () => {
      if (raf) window.cancelAnimationFrame(raf);
    };
  }, []);

  return <canvas ref={ref} className="lg-aurora" data-glisse-backdrop="" aria-hidden="true" />;
}
