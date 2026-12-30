import React from "react";

interface ActionButtonProps {
  label: string;
  isSaving: boolean;
  disabled?: boolean;
  onSubmit: () => void;
}

export function ActionButton({ label, isSaving, disabled, onSubmit }: ActionButtonProps) {
  const handleSubmit = () => {
    if (!disabled && !isSaving) {
      onSubmit();
    }
  };

  return (
    <button
      type="button"
      data-testid="submit-btn"
      aria-busy={isSaving}
      disabled={disabled || isSaving}
      onClick={handleSubmit}
      className="px-4 py-2 rounded bg-blue-600 text-white"
    >
      {isSaving ? "Saving..." : label}
    </button>
  );
}
