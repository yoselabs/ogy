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

/** The wheel contract: scale *= exp(-deltaY / 500). d3 multiplies by 2^delta, hence the division by ln 2. */
const wheelDelta = (event: WheelEvent): number => -event.deltaY / (500 * Math.LN2);

export function createCamera(stage: SVGSVGElement, viewport: SVGGElement, limits: Limits): CameraControl {
  const listeners: ((camera: Camera) => void)[] = [];
  const clamp = (scale: number) => Math.max(limits.min, Math.min(limits.max, scale));
  let current: Camera = { scale: 1, tx: 0, ty: 0 };
  const behaviour = zoom<SVGSVGElement, unknown>()
    .scaleExtent([limits.min, limits.max])
    .wheelDelta(wheelDelta)
    .on("zoom", (event: { transform: ZoomTransform }) => {
      const { k, x, y } = event.transform;
      current = { scale: k, tx: x, ty: y };
      viewport.setAttribute("transform", `translate(${x},${y}) scale(${k})`);
      viewport.setAttribute("data-scale", String(k));
      for (const listener of listeners) listener(current);
    });
  const selection = select(stage);
  selection.call(behaviour).on("dblclick.zoom", null);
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
