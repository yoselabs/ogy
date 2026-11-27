// The six behavioural defects are builder switches (CONTRACT section 6, ?defect=<name>); the harness only loads the page with the switch.
const hook = (name) => ({ kind: "hook", name });
export const c05 = hook("reroute-on-wheel");
export const c10 = hook("hover-redraw");
export const c12 = hook("clear-selection-on-hat");
export const c13 = hook("panel-fixed-detail");
export const c14 = hook("drop-field:serves");
export const c15 = hook("rewrap-on-wheel");
