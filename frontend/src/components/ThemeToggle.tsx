"use client";

import { Moon, Sun } from "lucide-react";
import { useEffect, useState } from "react";

/** Dark is the default identity. The choice is stored in this browser only. */
export function ThemeToggle() {
  const [light, setLight] = useState(false);
  useEffect(() => setLight(document.documentElement.dataset.theme === "light"), []);
  function flip() {
    const next = light ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("hawcrypt-theme", next);
    setLight(!light);
  }
  const label = light ? "Switch to dark appearance" : "Switch to light appearance";
  return (
    <button type="button" onClick={flip} aria-label={label} title={label}
      className="flex size-10 items-center justify-center rounded-xl text-text-2 transition-colors hover:bg-surface hover:text-text">
      {light ? <Moon className="size-[18px]" strokeWidth={1.5} /> : <Sun className="size-[18px]" strokeWidth={1.5} />}
    </button>
  );
}
