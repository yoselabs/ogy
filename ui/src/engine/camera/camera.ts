import { select } from "d3-selection";
import { zoom, zoomIdentity, type ZoomTransform } from "d3-zoom";
import type { Camera } from "../model/types";

// Pan and zoom as ONE transform on the viewport group. d3-zoom owns the gestures (wheel, drag, pinch, touch); nothing
// else is touched on a zoom: no template renders, no text is measured, no route is computed (CONTRACT section 5).

export interface Limits {
  readonly min: number;
  readonly max: number;
}

export interface CameraControl {
  get(): Camera;
  set(camera: Camera): void;
  /** Synchronous: scale about a world point (default: the point under the stage centre) and keep it where it is. */
  setScale(scale: number, wx?: number, wy?: number): void;
  onChange(listener: (camera: Camera) => void): void;
}

/** The wheel contract: target scale *= exp(-deltaY / 200), 2.5 times the step it had (1/500); a pinch is a wheel with ctrl. */
const WHEEL_STEP = 1 / 200;
/** Each frame covers this share of the way to the target scale: about 100 ms of ease at 60 frames a second. */
const EASE = 0.4;
const wheelFactor = (event: WheelEvent): number => {
  const px = event.deltaMode === 1 ? event.deltaY * 16 : event.deltaY;
  return Math.exp(-Math.max(-300, Math.min(300, px)) * WHEEL_STEP);
};

export function createCamera(stage: SVGSVGElement, viewport: SVGGElement, limits: Limits): CameraControl {
  const listeners: ((camera: Camera) => void)[] = [];
  const clamp = (scale: number) => Math.max(limits.min, Math.min(limits.max, scale));
  let current: Camera = { scale: 1, tx: 0, ty: 0 };
  const behaviour = zoom<SVGSVGElement, unknown>()
    .scaleExtent([limits.min, limits.max])
    .filter((event: Event) => event.type !== "wheel" && !(event as MouseEvent).button)
    .on("zoom", (event: { transform: ZoomTransform }) => {
      const { k, x, y } = event.transform;
      current = { scale: k, tx: x, ty: y };
      viewport.setAttribute("transform", `translate(${x},${y}) scale(${k})`);
      viewport.setAttribute("data-scale", String(k));
      for (const listener of listeners) listener(current);
    });
  const selection = select(stage);
  selection.call(behaviour).on("dblclick.zoom", null);
  // The wheel is ours, not d3's: a bigger step and a short ease toward a target scale that holds the point under the pointer.
  let target = 0;
  let focus: [number, number] = [0, 0];
  let frame = 0;
  const glide = (): void => {
    const k = current.scale;
    const done = Math.abs(target - k) / target < 0.003;
    selection.call(behaviour.scaleTo, done ? target : k + (target - k) * EASE, focus);
    if (done) frame = 0;
    else frame = requestAnimationFrame(glide);
  };
  stage.addEventListener(
    "wheel",
    (event) => {
      event.preventDefault();
      const rect = stage.getBoundingClientRect();
      focus = [event.clientX - rect.left, event.clientY - rect.top];
      target = clamp((frame ? target : current.scale) * wheelFactor(event));
      if (!frame) frame = requestAnimationFrame(glide);
    },
    { passive: false },
  );
  const set = (camera: Camera): void => {
    selection.call(behaviour.transform, zoomIdentity.translate(camera.tx, camera.ty).scale(clamp(camera.scale)));
  };
  return {
    get: () => current,
    set,
    setScale(scale, wx, wy) {
      const rect = stage.getBoundingClientRect();
      const [cx, cy] = [rect.width / 2, rect.height / 2];
      const worldX = wx ?? (cx - current.tx) / current.scale;
      const worldY = wy ?? (cy - current.ty) / current.scale;
      const keepX = wx === undefined ? cx : worldX * current.scale + current.tx;
      const keepY = wy === undefined ? cy : worldY * current.scale + current.ty;
      const k = clamp(scale);
      set({ scale: k, tx: keepX - worldX * k, ty: keepY - worldY * k });
    },
    onChange: (listener) => void listeners.push(listener),
  };
}
