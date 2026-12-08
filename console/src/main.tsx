import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import cssText from "./console.css?inline";
import App from "./App";
import { purgeLegacyAuthStorage } from "./api";

// 旧版本把管理员令牌放在 localStorage；进入玻璃控制台时先清除，
// 保证它会话迁移后不会被任何脚本再次自动使用。
purgeLegacyAuthStorage();

// studio/static/index.html sets this before any module runs, unless ?classic=1
// asks for the legacy zero-build console.
if ((window as any).__LG_CONSOLE__) {
  const style = document.createElement("style");
  style.id = "lg-console-style";
  style.textContent = cssText;
  document.head.appendChild(style);

  const host = document.createElement("div");
  host.id = "lg-console-root";
  document.body.appendChild(host);

  createRoot(host).render(
    <StrictMode>
      <App />
    </StrictMode>,
  );
  (window as any).__LG_MOUNTED__ = true;
}
