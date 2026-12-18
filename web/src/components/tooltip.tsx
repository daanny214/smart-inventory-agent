import { createContext, useContext, useState, type ReactNode } from "react";

type Tip = { text: string; x: number; y: number } | null;
const TipContext = createContext<(tip: Tip) => void>(() => {});

export const useTooltip = () => useContext(TipContext);

/** One floating tooltip for every chart on the page. */
export const TooltipProvider = ({ children }: { children: ReactNode }) => {
  const [tip, setTip] = useState<Tip>(null);
  return (
    <TipContext.Provider value={setTip}>
      {children}
      {tip && (
        <div
          className="tip"
          role="status"
          style={{
            left: Math.min(window.innerWidth - 250, Math.max(8, tip.x + 12)),
            top: Math.max(8, tip.y - 48),
          }}
        >
          {tip.text}
        </div>
      )}
    </TipContext.Provider>
  );
};
