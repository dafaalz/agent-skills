/**
 * Event-driven pointer capability manager.
 * Replaces broken static media queries on hybrid devices.
 */
export type PointerKind = "mouse" | "pen-hover" | "contact" | "unknown";

let installed = false;
let activeKind: PointerKind = "unknown";

export function getActivePointerKind(): PointerKind {
  return activeKind;
}

export function resetPointerKindOnHidden(): void {
  activeKind = "unknown";
}

export function setPointerKind(kind: PointerKind): void {
  if (kind === activeKind) return;
  activeKind = kind;
  if (typeof document === "undefined") return;

  const root = document.documentElement;
  root.toggleAttribute("data-hover-suppressed", kind === "contact");
  root.setAttribute("data-pointer-kind", kind);
}

export function handlePointer(event: {
  type: string;
  pointerType?: string;
  buttons?: number;
}): void {
  switch (event.pointerType) {
    case "mouse":
      return setPointerKind("mouse");
    case "touch":
      return setPointerKind("contact");
    case "pen": {
      // Screen contact: pointerdown, pointerup, buttons > 0
      const isContact =
        event.type === "pointerdown" ||
        event.type === "pointerup" ||
        (event.buttons ?? 0) > 0;
      if (isContact) return setPointerKind("contact");

      // Hovering pen: pointermove with buttons === 0
      // Do not gate on media queries like any-hover; trust OS to omit hover events on non-hover hardware
      return setPointerKind("pen-hover");
    }
    default:
      return setPointerKind("unknown");
  }
}

export function initPointerCapability(): () => void {
  if (typeof window === "undefined" || installed) return () => {};
  installed = true;

  const isCoarse =
    typeof window.matchMedia === "function" &&
    window.matchMedia("(hover: none) and (pointer: coarse)").matches;
  setPointerKind(isCoarse ? "contact" : "unknown");

  const opts = { passive: true, capture: true } as const;
  const eventTypes = ["pointerdown", "pointerup", "pointermove", "pointerenter"] as const;

  for (const t of eventTypes) {
    window.addEventListener(t, handlePointer as unknown as EventListener, opts);
  }

  // Reset activeKind to unknown on visibilitychange hidden without stripping data-hover-suppressed.
  // Preserving suppression across backgrounding prevents a 1-frame hover flash on touch devices when tab is restored.
  const onVisibilityChange = () => {
    if (typeof document !== "undefined" && document.visibilityState === "hidden") {
      activeKind = "unknown";
    }
  };
  if (typeof document !== "undefined") {
    document.addEventListener("visibilitychange", onVisibilityChange);
  }

  return () => {
    for (const t of eventTypes) {
      window.removeEventListener(t, handlePointer as unknown as EventListener, opts);
    }
    if (typeof document !== "undefined") {
      document.removeEventListener("visibilitychange", onVisibilityChange);
    }
    installed = false;
    activeKind = "unknown";
  };
}
