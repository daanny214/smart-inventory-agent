import { useTheme } from "../lib/theme";
import { Icon } from "./icons";

export const ThemeToggle = () => {
  const [theme, toggle] = useTheme();
  const next = theme === "dark" ? "cream-white" : "dark";
  return (
    <button className="theme" onClick={toggle} aria-label={`Switch to ${next} theme`} title={`Switch to ${next} theme`}>
      <Icon name={theme === "dark" ? "sun" : "moon"} />
    </button>
  );
};
