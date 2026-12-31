// Scroll-Walk and Inner-Scroller Inspection Protocol
// Execute in target browsing context after lazy assets have settled.
// Returns a JSON-serializable report. Suppresses transient ResizeObserver loop notifications.

function walkScrollContainers(root = document.scrollingElement) {
  const report = { root: null, ancestors: [], innerScrollers: [], roLoopObserved: false };
  if (!root || !root.ownerDocument || !root.ownerDocument.defaultView) {
    return report;
  }
  const win = root.ownerDocument.defaultView;

  const ro = new win.ResizeObserver(() => {});
  const originalOnError = win.onerror;
  win.onerror = (...args) => {
    if (String(args[0]).includes("ResizeObserver loop")) {
      report.roLoopObserved = true;
      return true;
    }
    return originalOnError ? originalOnError.apply(win, args) : false;
  };

  try {
    const rootStyle = win.getComputedStyle(root);
    report.root = {
      tag: root.tagName,
      scrollHeight: root.scrollHeight,
      clientHeight: root.clientHeight,
      overflowY: rootStyle.overflowY,
      containsPaint: String(rootStyle.contain || "").includes("paint")
    };

    for (const el of root.querySelectorAll("*")) {
      const cs = win.getComputedStyle(el);
      const scrollable = el.scrollHeight > el.clientHeight + 1;
      if (!scrollable) continue;
      const entry = {
        tag: el.tagName,
        className: el.className,
        scrollHeight: el.scrollHeight,
        clientHeight: el.clientHeight,
        overflowY: cs.overflowY,
        contain: cs.contain,
        paintClipped: cs.contain.includes("paint"),
        accessibleViaScroll: cs.overflowY === "auto" || cs.overflowY === "scroll"
      };
      if (entry.paintClipped && !entry.accessibleViaScroll) {
        report.innerScrollers.push({ ...entry, verdict: "inaccessible-clipped-content" });
      } else if (entry.accessibleViaScroll) {
        report.ancestors.push(entry);
      }
    }

    return report;
  } finally {
    win.onerror = originalOnError;
    ro.disconnect();
  }
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { walkScrollContainers };
}
