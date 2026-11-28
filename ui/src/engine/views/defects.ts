import type { CameraControl } from "../camera/camera";

// `?defect=<name>` switches on one deliberate behavioural defect so the independent harness can prove that its check
// bites (CONTRACT section 6, the HOOK defects). Absent from the URL, nothing here runs. Three are built.

export function installDefect(
  name: string | null,
  stage: SVGSVGElement,
  viewport: SVGGElement,
  camera: CameraControl,
  counters: { wrap: number },
): void {
  if (name === "reroute-on-wheel") {
    // a zoom that touches the routes: the shaft text of every arrow changes on each camera move
    camera.onChange(() => {
      for (const body of viewport.querySelectorAll(".edge-body")) body.setAttribute("d", `${body.getAttribute("d")} `);
    });
  }
  if (name === "rewrap-on-wheel") {
    // a zoom that wraps text again: the wrap counter moves on each camera move
    camera.onChange(() => {
      counters.wrap += 1;
    });
  }
  if (name === "hover-redraw") {
    // a hover that redraws the arrow: the node is replaced, not just given a class
    stage.addEventListener("mouseover", (event) => {
      const edge = (event.target as Element).closest(".edge");
      edge?.replaceWith(edge.cloneNode(true));
    });
  }
}
