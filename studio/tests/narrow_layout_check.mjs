#!/usr/bin/env node
/*
 * 窄屏 / RTL 浏览器实测：在 320 / 375 / 768 / 1440 四个宽度下逐语种切换
 * 玻璃控制台（默认页面）与旧版控制台（?classic=1），检查横向溢出、根节点
 * dir/lang、语言持久化、技术字段的 LTR 隔离、登录对话框不出屏、触摸目标高度。
 *
 * 认证走真实 Cookie 会话：页面内 fetch POST /api/admin/session/cookie，
 * 绝不向 Web Storage 写入管理员令牌（旧版 localStorage 令牌会被页面自行清除）。
 *
 * 独立、可跳过：找不到 Chrome 或可用 Python 解释器时打印 SKIP 并以 0 退出；
 * 设置 NARROW_LAYOUT_REQUIRE=1（CI 用）时跳过改为失败，防止门禁静默空转。
 * 用法：node studio/tests/narrow_layout_check.mjs
 */
import { spawn, spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import net from "node:net";
import os from "node:os";
import path from "node:path";

const HERE = import.meta.dirname;
const STUDIO = path.resolve(HERE, "..");
const ROOT = path.resolve(STUDIO, "..");
const PYTHON = process.env.PYTHON || path.join(ROOT, ".venv", "bin", "python");
const CHROME = process.env.CHROME
  || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const TOKEN = "narrow-layout-token-0123456789";
const WIDTHS = [320, 375, 768, 1440];
const HEIGHT = 900;

const failures = [];
let checks = 0;
function expect(label, ok, detail = "") {
  checks += 1;
  if (!ok) failures.push(`${label}${detail ? `: ${detail}` : ""}`);
}

function freePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.on("error", reject);
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function waitFor(fn, timeoutMs, what) {
  const deadline = Date.now() + timeoutMs;
  for (;;) {
    try {
      const value = await fn();
      if (value) return value;
    } catch { /* keep polling */ }
    if (Date.now() > deadline) throw new Error(`超时等待 ${what}`);
    await sleep(100);
  }
}

class CDP {
  constructor(url) {
    this.seq = 0;
    this.pending = new Map();
    this.ws = new WebSocket(url);
    this.ready = new Promise((resolve, reject) => {
      this.ws.addEventListener("open", resolve);
      this.ws.addEventListener("error", reject);
    });
    this.ws.addEventListener("message", (ev) => {
      let msg;
      try { msg = JSON.parse(ev.data); } catch { return; }
      if (!msg.id) return;
      const slot = this.pending.get(msg.id);
      if (!slot) return;
      this.pending.delete(msg.id);
      if (msg.error) slot.reject(new Error(`${slot.method}: ${msg.error.message}`));
      else slot.resolve(msg.result);
    });
  }
  send(method, params = {}) {
    const id = ++this.seq;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject, method });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  close() { try { this.ws.close(); } catch { /* already gone */ } }
}

async function evaluate(cdp, expression) {
  const out = await cdp.send("Runtime.evaluate", {
    expression, awaitPromise: true, returnByValue: true,
  });
  if (out.exceptionDetails) {
    throw new Error(out.exceptionDetails.text || "Runtime.evaluate 抛异常");
  }
  return out.result.value;
}

async function setWidth(cdp, width) {
  await cdp.send("Emulation.setDeviceMetricsOverride", {
    width, height: HEIGHT, deviceScaleFactor: 1, mobile: false,
  });
  await settle(cdp);
}

async function settle(cdp) {
  await evaluate(cdp, "new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))");
}

// 玻璃控制台监听 storage 事件同步语种；旧版控制台走 I18N.set。两者都写
// popopx.locale，因此测试的切换路径与真实用户操作一致。
async function setLocale(cdp, code) {
  await evaluate(cdp, `(() => {
    localStorage.setItem("popopx.locale", ${JSON.stringify(code)});
    if (window.__LG_MOUNTED__) {
      window.dispatchEvent(new StorageEvent("storage", {
        key: "popopx.locale", newValue: ${JSON.stringify(code)}, storageArea: localStorage,
      }));
    } else if (window.I18N) {
      I18N.set(${JSON.stringify(code)});
    }
  })()`);
  await waitFor(
    () => evaluate(cdp, `document.documentElement.lang === ${JSON.stringify(code)}`),
    5000, `语种 ${code} 生效`,
  );
  await settle(cdp);
}

function overflowProbe(selector) {
  return `(() => {
    const root = document.documentElement;
    const samples = [...document.querySelectorAll(${JSON.stringify(selector)})];
    const bad = samples.filter((el) => {
      const cs = getComputedStyle(el);
      return cs.direction !== "ltr" || cs.unicodeBidi !== "isolate";
    }).map((el) => (el.id || el.className || el.tagName).toString().slice(0, 50));
    return {
      dir: root.getAttribute("dir"), lang: root.lang,
      scrollWidth: Math.max(root.scrollWidth, document.body.scrollWidth),
      innerWidth: window.innerWidth,
      stored: localStorage.getItem("popopx.locale"),
      samples: samples.length,
      bidiViolations: bad,
      dirAttrViolations: samples.filter((el) => el.getAttribute("dir") !== "auto")
        .map((el) => (el.id || el.className || el.tagName).toString().slice(0, 50)),
      offenders: [...document.querySelectorAll("body *")].filter((el) => {
        const r = el.getBoundingClientRect();
        return r.width > 0 && (r.right > window.innerWidth + 1 || r.left < -1);
      }).slice(0, 6).map((el) => (el.id || el.tagName.toLowerCase() + "." + String(el.className)).slice(0, 60)),
    };
  })()`;
}

const GLASS_SAMPLES = ".lg-mono, .lg-kv dd";
const CLASSIC_SAMPLES = "pre, input.mono, textarea.mono, .kv dd, .node";

async function main() {
  // PYTHON 可能是绝对路径（本地 .venv）或 PATH 上的命令名（CI 的 python3），
  // existsSync 对命令名永远为假——用一次真实调用判定解释器可用性。
  const pythonOk = (() => {
    try {
      return spawnSync(PYTHON, ["--version"], { stdio: "ignore" }).status === 0;
    } catch {
      return false;
    }
  })();
  if (!existsSync(CHROME) || !pythonOk) {
    const missing = existsSync(CHROME) ? `Python 解释器（${PYTHON}）` : "Chrome";
    console.log(`SKIP 窄屏实测：${missing} 不存在`);
    if (process.env.NARROW_LAYOUT_REQUIRE === "1") {
      console.error("NARROW_LAYOUT_REQUIRE=1：跳过硬失败");
      process.exitCode = 1;
    }
    return;
  }

  const dataDir = await mkdtemp(path.join(os.tmpdir(), "narrow-layout-data-"));
  const chromeDir = await mkdtemp(path.join(os.tmpdir(), "narrow-layout-chrome-"));
  const port = await freePort();
  const base = `http://127.0.0.1:${port}`;
  let server = null;
  let chrome = null;
  let cdp = null;

  try {
    server = spawn(PYTHON, ["-m", "app.main", "--host", "127.0.0.1", "--port", String(port),
      "--data-dir", dataDir, "--token", TOKEN], { cwd: STUDIO, stdio: "ignore" });
    let serverExit = null;
    server.on("exit", (code) => { serverExit = code; });
    await waitFor(async () => {
      if (serverExit !== null) throw new Error(`服务进程退出（code=${serverExit}）`);
      return (await fetch(`${base}/healthz`)).ok;
    }, 30000, "控制台服务");

    // 建一个 Bot，让玻璃卡片与旧版表格在窄屏下有真实内容。
    const made = await fetch(`${base}/api/admin/bots`, {
      method: "POST",
      headers: { "content-type": "application/json", authorization: `Bearer ${TOKEN}` },
      body: JSON.stringify({ name: "narrow", start: false }),
    });
    expect("预置 Bot 创建成功", made.ok, String(made.status));

    chrome = spawn(CHROME, [
      "--headless=new", "--no-first-run", "--no-default-browser-check",
      "--disable-gpu", "--hide-scrollbars", "--remote-debugging-port=0",
      `--user-data-dir=${chromeDir}`, "about:blank",
    ], { stdio: "ignore" });
    const devtools = await waitFor(async () => {
      const file = path.join(chromeDir, "DevToolsActivePort");
      if (!existsSync(file)) return null;
      const [debugPort] = (await readFile(file, "utf8")).split("\n");
      return debugPort ? Number(debugPort) : null;
    }, 20000, "Chrome DevTools 端口");
    const target = await (await fetch(`http://127.0.0.1:${devtools}/json/new?about:blank`, {
      method: "PUT",
    })).json();
    cdp = new CDP(target.webSocketDebuggerUrl);
    await cdp.ready;
    await cdp.send("Page.enable");
    await cdp.send("Runtime.enable");
    await setWidth(cdp, WIDTHS[0]);

    // ---- 未登录冷启动：登录对话框出现在 320px 且不出屏，存储里没有令牌 ----
    await cdp.send("Page.navigate", { url: `${base}/` });
    await waitFor(() => evaluate(cdp, "!!window.__LG_MOUNTED__"), 20000, "玻璃控制台挂载");
    // 令牌门要等会话探测（GET /api/admin/session）返回 401 后才 open；
    // 只等 __LG_MOUNTED__ 会在慢机器上量到「还没弹出来」的中间态。
    await waitFor(
      () => evaluate(cdp, "!!document.querySelector('#lg-console-root dialog[open]')"),
      10000, "玻璃令牌门浮现");
    const cold = await evaluate(cdp, `(() => {
      const dialog = document.querySelector("#lg-console-root dialog[open]");
      const rect = dialog ? dialog.getBoundingClientRect() : null;
      return {
        gateOpen: !!dialog,
        rect: rect && { left: rect.left, right: rect.right, width: rect.width },
        innerWidth: window.innerWidth,
        tokenInDom: document.documentElement.outerHTML.includes(${JSON.stringify(TOKEN)}),
        tokenInUrl: location.href.includes(${JSON.stringify(TOKEN)}),
        keys: Object.keys(localStorage).concat(Object.keys(sessionStorage)),
      };
    })()`);
    expect("玻璃控制台未登录时弹出令牌门", cold.gateOpen, JSON.stringify(cold.rect));
    expect("玻璃令牌门在 320px 内完整可见",
      !!cold.rect && cold.rect.width > 0 && cold.rect.left >= -1 && cold.rect.right <= cold.innerWidth + 1,
      JSON.stringify(cold.rect));
    expect("页面 DOM/URL 不含管理员令牌", !cold.tokenInDom && !cold.tokenInUrl, JSON.stringify(cold));
    expect("冷启动后 Web Storage 无任何条目（旧令牌已被清除）",
      cold.keys.length === 0, cold.keys.join(","));

    // ---- 用真实 Cookie 会话登录（令牌只出现在本次请求头里）----
    const loginStatus = await evaluate(cdp, `fetch("/api/admin/session/cookie", {
      method: "POST", credentials: "same-origin", redirect: "error",
      headers: { "X-Studio-Token": ${JSON.stringify(TOKEN)} },
    }).then((res) => res.status)`);
    expect("Cookie 会话交换成功", loginStatus === 200, String(loginStatus));

    const pages = [
      {
        name: "玻璃控制台",
        url: `${base}/`,
        ready: "window.__LG_MOUNTED__ && document.querySelectorAll('" + GLASS_SAMPLES + "').length > 0",
        samples: GLASS_SAMPLES,
        // 玻璃页把旧版控制台的标记留在 DOM 里当回退，弹窗与触摸目标只看玻璃根。
        scope: "#lg-console-root",
        gateSelector: "#lg-console-root dialog[open]",
        touchSelector: "#lg-console-root .lg-toolbar-wrap button, #lg-console-root .lg-capsulebar button, #lg-console-root .lg-card-actions button, #lg-console-root .lg-view-head button",
      },
      {
        name: "旧版控制台",
        url: `${base}/?classic=1`,
        ready: "!!(window.I18N && window.I18N.catalog().locales.length) && !window.__LG_MOUNTED__",
        samples: CLASSIC_SAMPLES,
        scope: "body",
        gateSelector: "#d-gate[open]",
        touchSelector: ".tools .btn, .nav button",
      },
    ];

    let locales = null;

    for (const page of pages) {
      await cdp.send("Page.navigate", { url: page.url });
      await waitFor(() => evaluate(cdp, page.ready), 20000, `${page.name} 就绪`);
      await settle(cdp);

      const authed = await evaluate(cdp, `(() => ({
        gate: !!document.querySelector(${JSON.stringify(page.gateSelector)}),
        modalLeftovers: document.querySelectorAll(${JSON.stringify(page.gateSelector)}).length,
      }))()`);
      expect(`${page.name} 已有会话时不再要求令牌`, !authed.gate, JSON.stringify(authed));

      if (!locales) {
        locales = await evaluate(cdp, "window.I18N.catalog().locales");
        expect("页面内嵌 21 个语种", locales.length === 21, String(locales.length));
      }

      for (const width of WIDTHS) {
        await setWidth(cdp, width);
        for (const locale of locales) {
          await setLocale(cdp, locale);
          const got = await evaluate(cdp, overflowProbe(page.samples));
          const rtl = locale === "ar";
          const tag = `${page.name} ${locale} ${width}px`;
          expect(`${tag} 根节点 dir`, got.dir === (rtl ? "rtl" : "ltr"), String(got.dir));
          expect(`${tag} 根节点 lang`, got.lang === locale, String(got.lang));
          expect(`${tag} 写入本地存储`, got.stored === locale, String(got.stored));
          expect(`${tag} 无横向溢出`,
            got.scrollWidth <= got.innerWidth + 1,
            `${got.scrollWidth} > ${got.innerWidth} [${got.offenders.join(" | ")}]`);
          expect(`${tag} 技术字段 LTR 隔离`,
            got.bidiViolations.length === 0, got.bidiViolations.join(","));
          if (page.samples === GLASS_SAMPLES) {
            expect(`${tag} 技术字段 dir=auto 属性`,
              got.dirAttrViolations.length === 0, got.dirAttrViolations.join(","));
          }
          expect(`${tag} 存在技术字段样本`, got.samples > 0, String(got.samples));
        }
      }

      // 触摸目标：320px 下可见按钮的渲染高度不低于 22px。
      await setWidth(cdp, 320);
      const touch = await evaluate(cdp, `(() => {
        const list = [...document.querySelectorAll(${JSON.stringify(page.touchSelector)})]
          .filter((el) => {
            const r = el.getBoundingClientRect();
            return r.width > 0 && r.height > 0;
          })
          .map((el) => el.getBoundingClientRect().height);
        return { count: list.length, min: list.length ? Math.min(...list) : 0 };
      })()`);
      expect(`${page.name} 触摸目标数量足够`, touch.count >= 3, String(touch.count));
      expect(`${page.name} 触摸目标高度 ≥ 22px`, touch.min >= 22, String(touch.min));

      // 刷新后仍记住阿拉伯语，且 boot 阶段就恢复 RTL。
      await setLocale(cdp, "ar");
      await cdp.send("Page.reload");
      await waitFor(
        () => evaluate(cdp, `document.documentElement.lang === "ar"`),
        20000, `${page.name} 刷新后语种恢复`,
      );
      await waitFor(() => evaluate(cdp, page.ready), 20000, `${page.name} 刷新后就绪`);
      await settle(cdp);
      const restored = await evaluate(cdp, overflowProbe(page.samples));
      expect(`${page.name} 刷新后仍是 ar`,
        restored.lang === "ar" && restored.stored === "ar", `${restored.lang}/${restored.stored}`);
      expect(`${page.name} 刷新后仍是 RTL`, restored.dir === "rtl", String(restored.dir));
      expect(`${page.name} 刷新后无横向溢出`,
        restored.scrollWidth <= restored.innerWidth + 1,
        `${restored.scrollWidth} > ${restored.innerWidth}`);
      if (page.samples === GLASS_SAMPLES) {
        expect(`${page.name} 刷新后仍保留 dir=auto`,
          restored.dirAttrViolations.length === 0, restored.dirAttrViolations.join(","));
      }

      if (process.env.SHOTS_DIR) {
        await mkdir(process.env.SHOTS_DIR, { recursive: true });
        for (const shot of [{ width: 320, height: 900, tag: "320" },
          { width: 1440, height: 900, tag: "1440" }]) {
          await setWidth(cdp, shot.width);
          for (const locale of ["en", "ar"]) {
            await setLocale(cdp, locale);
            await sleep(120);
            const png = await cdp.send("Page.captureScreenshot", { format: "png" });
            const name = `${page.name}-${shot.tag}-${locale}.png`;
            await writeFile(path.join(process.env.SHOTS_DIR, name), Buffer.from(png.data, "base64"));
            const headClip = shot.tag === "320"
              ? { x: 0, y: 0, width: 320, height: 240, scale: 2 }
              : { x: 0, y: 0, width: 460, height: 90, scale: 2 };
            const head = await cdp.send("Page.captureScreenshot", { format: "png", clip: headClip });
            await writeFile(path.join(process.env.SHOTS_DIR, `${page.name}-${shot.tag}-${locale}-head.png`),
              Buffer.from(head.data, "base64"));
          }
        }
      }
    }

    // ---- 交互断言（A-19）：语种选择器真实切换、CSRF 双重提交、HttpOnly 令牌 ----
    await cdp.send("Page.navigate", { url: `${base}/` });
    await waitFor(() => evaluate(cdp, "!!window.__LG_MOUNTED__"), 20000, "玻璃控制台挂载（交互）");
    await waitFor(
      () => evaluate(cdp, `document.querySelectorAll("${GLASS_SAMPLES}").length > 0`),
      20000, "玻璃技术字段样本（交互）",
    );
    await settle(cdp);

    const picker = await evaluate(cdp, `(() => {
      const select = document.querySelector("#lg-console-root select");
      if (!select) return { found: false, options: 0 };
      const setter = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set;
      setter.call(select, "en");
      select.dispatchEvent(new Event("change", { bubbles: true }));
      return { found: true, options: select.options.length };
    })()`);
    expect("语种选择器是原生 select", picker.found === true, JSON.stringify(picker));
    expect("语种选择器包含全部 21 个语种", picker.options === 21, String(picker.options));
    await waitFor(() => evaluate(cdp, `document.documentElement.lang === "en"`), 5000, "选择器切回 en");
    // 语种状态与工具条标签的提交存在极短过渡窗口：以「工具条已收敛到英文」
    // 为测量前提，而不是只等 html.lang（首轮实测曾在此窗口捕到旧标签）。
    await waitFor(() => evaluate(cdp, `(() => {
      const buttons = [...document.querySelectorAll("#lg-console-root button")]
        .map((b) => b.textContent.trim());
      return buttons.includes("Refresh") && !buttons.includes("تحديث");
    })()`), 5000, "工具条收敛到英文");
    await settle(cdp);
    const en = await evaluate(cdp, `(() => {
      const select = document.querySelector("#lg-console-root select");
      return {
        refresh: [...document.querySelectorAll("#lg-console-root button")]
          .some((b) => b.textContent.trim() === "Refresh"),
        label: select ? select.getAttribute("aria-label") : "",
      };
    })()`);
    expect("en 下工具条显示 Refresh", en.refresh, en.label);
    expect("en 下选择器 aria-label 为 Language", en.label === "Language", String(en.label));

    await evaluate(cdp, `(() => {
      const select = document.querySelector("#lg-console-root select");
      const setter = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set;
      setter.call(select, "ar");
      select.dispatchEvent(new Event("change", { bubbles: true }));
    })()`);
    await waitFor(() => evaluate(cdp, `document.documentElement.lang === "ar"`), 5000, "选择器切到 ar");
    await waitFor(() => evaluate(cdp, `(() => {
      const buttons = [...document.querySelectorAll("#lg-console-root button")]
        .map((b) => b.textContent.trim());
      return buttons.includes("تحديث") && !buttons.includes("Refresh");
    })()`), 5000, "工具条收敛到阿拉伯语");
    await settle(cdp);
    const ar = await evaluate(cdp, `(() => {
      const buttons = [...document.querySelectorAll("#lg-console-root button")]
        .map((b) => b.textContent.trim());
      const select = document.querySelector("#lg-console-root select");
      return {
        dir: document.documentElement.getAttribute("dir"),
        stored: localStorage.getItem("popopx.locale"),
        translated: buttons.includes("تحديث"),
        englishGone: !buttons.includes("Refresh"),
        label: select ? select.getAttribute("aria-label") : "",
      };
    })()`);
    expect("选择器切换后根节点 dir=rtl", ar.dir === "rtl", String(ar.dir));
    expect("选择器切换写入 popopx.locale=ar", ar.stored === "ar", String(ar.stored));
    expect("选择器切换后工具条显示阿拉伯语（تحديث）", ar.translated, String(ar.label));
    expect("选择器切换后英文 Refresh 消失", ar.englishGone, String(ar.translated));
    expect("选择器 aria-label 随语种翻译（اللغة）", ar.label === "اللغة", String(ar.label));

    // 浏览器内真实同源 fetch（cookie 认证）：无 CSRF 头 → 403 csrf_failed；
    // 带可读 studio_csrf → 通过 CSRF 门进入参数校验 400；HttpOnly 令牌不可见。
    const csrf = await evaluate(cdp, `(async () => {
      const post = (extra, body) => fetch("/api/admin/bots", {
        method: "POST", credentials: "same-origin", redirect: "error",
        headers: { "content-type": "application/json", ...extra },
        body: JSON.stringify(body),
      }).then(async (res) => ({ status: res.status, json: await res.json().catch(() => ({})) }));
      const bare = await post({}, { name: "csrf-probe", start: false });
      const match = document.cookie.match(/(?:^|;\\s*)studio_csrf=([^;]*)/);
      const csrfValue = match ? decodeURIComponent(match[1]) : "";
      const guarded = await post({ "X-CSRF-Token": csrfValue }, { name: "" });
      return {
        bareStatus: bare.status,
        bareError: String(bare.json.error || ""),
        guardedStatus: guarded.status,
        csrfLength: csrfValue.length,
        cookie: document.cookie,
      };
    })()`);
    expect("Cookie 会话下无 CSRF 头的写请求被 403 拒绝",
      csrf.bareStatus === 403, String(csrf.bareStatus));
    expect("CSRF 拒绝使用 csrf_failed 错误码", csrf.bareError === "csrf_failed", csrf.bareError);
    expect("studio_csrf 可被脚本读取且非空", csrf.csrfLength >= 16, String(csrf.csrfLength));
    expect("HttpOnly studio_token 不出现在 document.cookie",
      !csrf.cookie.includes("studio_token"), csrf.cookie);
    expect("带 CSRF 头的同源写请求通过 CSRF 门（进入参数校验 400）",
      csrf.guardedStatus === 400, String(csrf.guardedStatus));

    if (failures.length) {
      console.error(`窄屏/RTL 实测失败 ${failures.length}/${checks} 条：`);
      for (const line of failures) console.error(`  - ${line}`);
      process.exitCode = 1;
    } else {
      console.log(
        `窄屏/RTL 实测通过：${checks} 条断言`
        + `（2 页 × ${locales.length} 语种 × ${WIDTHS.length} 宽度 + 登录/模态/触摸目标/交互）`,
      );
    }
  } finally {
    cdp?.close();
    chrome?.kill("SIGKILL");
    server?.kill("SIGTERM");
    await sleep(200);
    await rm(dataDir, { recursive: true, force: true });
    await rm(chromeDir, { recursive: true, force: true });
  }
}

main().catch((err) => {
  console.error(`窄屏/RTL 实测出错：${err.message}`);
  process.exitCode = 1;
});
