let installed = false;
let activeKind = "unknown";
export function getActivePointerKind() {
    return activeKind;
}
export function resetPointerKindOnHidden() {
    activeKind = "unknown";
}
export function setPointerKind(kind) {
    if (kind === activeKind)
        return;
    activeKind = kind;
    if (typeof document === "undefined")
        return;
    const root = document.documentElement;
    root.toggleAttribute("data-hover-suppressed", kind === "contact");
    root.setAttribute("data-pointer-kind", kind);
}
export function handlePointer(event) {
    switch (event.pointerType) {
        case "mouse":
            return setPointerKind("mouse");
        case "touch":
            return setPointerKind("contact");
        case "pen": {
            // Screen contact: pointerdown, pointerup, buttons > 0
            const isContact = event.type === "pointerdown" ||
                event.type === "pointerup" ||
                (event.buttons ?? 0) > 0;
            if (isContact)
                return setPointerKind("contact");
            // Hovering pen: pointermove with buttons === 0
            // Do not gate on media queries like any-hover; trust OS to omit hover events on non-hover hardware
            return setPointerKind("pen-hover");
        }
        default:
            return setPointerKind("unknown");
    }
}
export function initPointerCapability() {
    if (typeof window === "undefined" || installed)
        return () => { };
    installed = true;
    const isCoarse = typeof window.matchMedia === "function" &&
        window.matchMedia("(hover: none) and (pointer: coarse)").matches;
    setPointerKind(isCoarse ? "contact" : "unknown");
    const opts = { passive: true, capture: true };
    const eventTypes = ["pointerdown", "pointerup", "pointermove", "pointerenter"];
    for (const t of eventTypes) {
        window.addEventListener(t, handlePointer, opts);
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
            window.removeEventListener(t, handlePointer, opts);
        }
        if (typeof document !== "undefined") {
            document.removeEventListener("visibilitychange", onVisibilityChange);
        }
        installed = false;
        activeKind = "unknown";
    };
}
