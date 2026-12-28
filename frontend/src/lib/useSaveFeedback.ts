import { useCallback, useEffect, useRef, useState } from "react";

export function useSaveFeedback(durationMs = 2000) {
  const [saved, setSaved] = useState(false);
  const timerRef = useRef<number | null>(null);

  const triggerSaved = useCallback(() => {
    setSaved(true);
    if (timerRef.current) window.clearTimeout(timerRef.current);
    timerRef.current = window.setTimeout(() => setSaved(false), durationMs);
  }, [durationMs]);

  useEffect(() => {
    return () => {
      if (timerRef.current) window.clearTimeout(timerRef.current);
    };
  }, []);

  return { saved, triggerSaved };
}
