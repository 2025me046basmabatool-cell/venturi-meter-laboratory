import { useId, useState } from "react";

/** Small (i) button that shows an engineering explanation on hover, keyboard focus or tap. */
export function Info({ text, label = "More information" }: { text: string; label?: string }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  if (!text) return null;
  return (
    <span className="info" onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)}>
      <button type="button" className="info-btn" aria-label={label} aria-describedby={open ? id : undefined}
        aria-expanded={open} onClick={() => setOpen((o) => !o)} onBlur={() => setOpen(false)}
        onKeyDown={(e) => e.key === "Escape" && setOpen(false)}>i</button>
      {open && <span role="tooltip" id={id} className="info-pop">{text}</span>}
    </span>
  );
}
