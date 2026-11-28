import React, { useState } from "react";
import { createPortal } from "react-dom";

/**
 * Subgrid layout with container query card and containment patterns.
 * Demonstrates:
 * 1. Portaled overlays when contain: layout is active.
 * 2. contain: style on inner content when local un-portaled absolute positioning is needed.
 * 3. Explicit inline-size: 100% and min-inline-size: 0 to prevent subgrid track collapse.
 * 4. Annotation with data-local-overlay for intentional cell-local absolutes.
 */
export function SubgridContainerFixture() {
  const [portaledOpen, setPortaledOpen] = useState(false);
  const [localMenuOpen, setLocalMenuOpen] = useState(false);

  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "repeat(3, 1fr)",
        gap: "1rem",
      }}
    >
      <div className="subgrid-row" style={{ display: "grid", gridTemplateColumns: "subgrid" }}>
        {/* Pattern A: contain: layout style isolates tracks; fixed AND absolute overlays portal out */}
        <div
          className="cell-wrapper"
          style={{
            contain: "layout style",
            position: "relative",
          }}
        >
          <div
            className="cq-card"
            style={{
              containerType: "inline-size",
              inlineSize: "100%",
              minInlineSize: 0,
            }}
          >
            <p>Cell with layout containment</p>
            <button type="button" onClick={() => setPortaledOpen((v) => !v)}>
              Toggle Portaled Popover
            </button>
            {/* Intentional cell-local absolute element annotated with data-local-overlay */}
            <span
              data-local-overlay="true"
              style={{
                position: "absolute",
                top: "4px",
                right: "4px",
                fontSize: "10px",
              }}
            >
              Badge
            </span>
          </div>

          {/* Overlays must portal to body when ancestor has contain: layout */}
          {portaledOpen &&
            typeof document !== "undefined" &&
            createPortal(
              <div
                role="dialog"
                style={{
                  position: "fixed",
                  top: "20%",
                  left: "50%",
                  transform: "translateX(-50%)",
                  zIndex: 9999,
                  background: "white",
                  padding: "1rem",
                }}
              >
                Portaled Popover (Viewport relative)
              </div>,
              document.body
            )}
        </div>

        {/* Pattern B: position: relative without contain: layout; inner cell uses contain: style */}
        <div
          className="cell-wrapper-local"
          style={{
            position: "relative", // No contain: layout
          }}
        >
          <div
            className="cell-content"
            style={{
              contain: "style", // WebKit gracefully omits; Blink/Gecko isolate styles
            }}
          >
            <div
              className="cq-card"
              style={{
                containerType: "inline-size",
                inlineSize: "100%",
                minInlineSize: 0,
              }}
            >
              <p>Cell with local absolute menu</p>
              <button type="button" onClick={() => setLocalMenuOpen((v) => !v)}>
                Toggle Local Menu
              </button>
            </div>
          </div>

          {/* Local absolute menu positioned relative to cell-wrapper-local */}
          {localMenuOpen && (
            <div
              role="menu"
              data-local-overlay="true"
              style={{
                position: "absolute",
                top: "100%",
                left: 0,
                zIndex: 100,
                background: "white",
                border: "1px solid #ccc",
              }}
            >
              Local Dropdown Item
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
