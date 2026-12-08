#!/usr/bin/env python3
"""安全回归演练：SSRF 出网守卫、safe_fs 符号链接拒绝、单实例运行锁、
A2A nonce 并发一次性、旧版控制台静态不变量。

全部为本地、确定性断言（唯一的外部交互是 ``localhost`` 的本机解析），
不依赖 Docker / 网络 / 真实凭据。
运行：cd studio && python3 tests/security_regression.py
"""

from __future__ import annotations

import asyncio
import ipaddress
import os
import sqlite3  # noqa: F401 - 保持与 CI drills 的依赖形状一致
import stat
import sys
import tempfile
import threading
import traceback
from pathlib import Path

STUDIO_DIR = Path(__file__).resolve().parents[1]
if str(STUDIO_DIR) not in sys.path:
    sys.path.insert(0, str(STUDIO_DIR))

from app import main as main_mod, net_guard, safe_fs
from app.a2a import NonceCache
from app.config import SECURE_FILE_MODE, Settings
from app.runtime_lock import LOCK_FILENAME, RuntimeLock, RuntimeLockError

checks = 0
failures = 0


def expect(label: str, want, got) -> None:
    global checks, failures
    checks += 1
    if want != got:
        failures += 1
        print(f"FAIL {label}：want={want!r} got={got!r}", file=sys.stderr)
    else:
        print(f"ok {label}")


def expect_code(label: str, fn, code: str) -> None:
    """断言调用抛出带指定稳定 code 的异常。"""
    global checks, failures
    checks += 1
    try:
        fn()
    except Exception as exc:  # noqa: BLE001 - 按 code 断言是演练的本意
        got = getattr(exc, "code", type(exc).__name__)
        if got != code:
            failures += 1
            print(f"FAIL {label}：want code={code!r} got={got!r}（{exc}）", file=sys.stderr)
        else:
            print(f"ok {label}")
        return
    failures += 1
    print(f"FAIL {label}：预期 {code!r} 但成功返回", file=sys.stderr)


def expect_raises_text(label: str, fn, needle: str) -> None:
    global checks, failures
    checks += 1
    try:
        fn()
    except Exception as exc:  # noqa: BLE001
        if needle not in str(exc):
            failures += 1
            print(f"FAIL {label}：异常不含 {needle!r}（{exc}）", file=sys.stderr)
        else:
            print(f"ok {label}")
        return
    failures += 1
    print(f"FAIL {label}：预期抛错但成功返回", file=sys.stderr)


# ---------------------------------------------------------------- A. SSRF
def check_net_guard() -> None:
    ng = net_guard
    ng.clear_cache()

    expect_code(
        "http 远端错误码 bad_scheme",
        lambda: ng.check_url("http://example.com/hook"),
        "bad_scheme",
    )
    expect_code(
        "协议相对 URL 被拒",
        lambda: ng.check_url("//example.com/x"),
        "bad_scheme",
    )
    expect_code(
        "URL 内嵌账号密码被拒",
        lambda: ng.check_url("https://user:pass@example.com/x"),
        "bad_url",
    )
    expect_code(
        "URL 含空白被拒",
        lambda: ng.check_url("https://example.com/a b"),
        "bad_url",
    )
    expect_code(
        "云 metadata 主机名被拒",
        lambda: ng.check_url("https://metadata.google.internal/x"),
        "blocked_host",
    )
    expect_code(
        "metadata IP 字面量被拒",
        lambda: ng.check_url("https://169.254.169.254/latest/meta-data/"),
        "blocked_address",
    )
    expect_code(
        "私有地址字面量被拒",
        lambda: ng.check_url("https://10.0.0.5/x"),
        "blocked_address",
    )
    expect_code(
        "IPv4-mapped 回环（::ffff:127.0.0.1）被拒",
        lambda: ng.check_url("https://[::ffff:127.0.0.1]/x"),
        "blocked_address",
    )
    expect_code(
        "回环默认禁止出网",
        lambda: ng.check_url("https://127.0.0.1/x"),
        "blocked_address",
    )
    loop_target = ng.check_url("https://127.0.0.1/x", allow_loopback=True)
    expect("显式 allow_loopback 才放行回环", 443, loop_target.port)
    expect_code(
        "非白名单端口被拒",
        lambda: ng.check_url("https://example.com:8443/x"),
        "bad_port",
    )
    hook = ng.check_url("https://example.com:8443/hook?q=1", ports=ng.WEBHOOK_PORTS)
    expect("Webhook 授权端口 8443 放行", 8443, hook.port)
    expect("Host 头携带非默认端口", "example.com:8443", hook.host_header)

    mapped, reason = ng.ip_allowed(ipaddress.ip_address("::ffff:169.254.169.254"))
    expect("mapped IPv6 先归一化再判 metadata", (False, "metadata 地址"), (mapped, reason))
    expect("AWS IMDS IPv6 被拒", (False, "metadata 地址"),
           ng.ip_allowed(ipaddress.ip_address("fd00:ec2::254")))
    expect("公网 IPv4 放行（负控制）", (True, ""),
           ng.ip_allowed(ipaddress.ip_address("93.184.216.34")))
    expect("公网 IPv6 放行（负控制）", (True, ""),
           ng.ip_allowed(ipaddress.ip_address("2606:4700:4700::1111")))

    expect_code(
        "resolve_checked 拒绝回环字面量",
        lambda: ng.resolve_checked("127.0.0.1", 443),
        "blocked_address",
    )
    expect("resolve_checked 公网字面量直通（负控制）",
           ["93.184.216.34"], ng.resolve_checked("93.184.216.34", 443))

    # DNS 缓存只缓存解析结果，策略按本次调用的 allow_loopback 重新判定。
    expect_code(
        "localhost 解析结果默认被拒",
        lambda: ng.resolve_checked("localhost", 443),
        "blocked_address",
    )
    ips = ng.resolve_checked("localhost", 443, allow_loopback=True)
    expect("allow_loopback 时 localhost 返回地址", True, len(ips) >= 1)
    expect_code(
        "缓存命中不绕过策略（再次默认拒绝）",
        lambda: ng.resolve_checked("localhost", 443),
        "blocked_address",
    )

    target = ng.check_url("https://example.com/hook?q=1")
    pinned, headers, extensions = ng.pinned_target(target, "93.184.216.34")
    expect("钉扎连接地址是已校验 IP", "https://93.184.216.34/hook?q=1", pinned)
    expect("钉扎后 Host 头保留原域名", "example.com", headers["Host"])
    expect("钉扎后 SNI 保留原域名", "example.com", extensions["sni_hostname"])

    def egress(status: int, chunks):
        class FakeResponse:
            status_code = status

            def __init__(self) -> None:
                self.headers = {}
                self.closed = False

            async def aiter_bytes(self):
                for chunk in chunks:
                    yield chunk

            async def aclose(self) -> None:
                self.closed = True

        class FakeClient:
            def __init__(self) -> None:
                self.response = FakeResponse()
                self.url = ""

            def build_request(self, method, url, *, headers=None, content=None,
                              json=None, timeout=None):
                self.url = url
                return {"method": method, "url": url}

            async def send(self, request, stream=True):
                return self.response

        client = FakeClient()
        return client

    client = egress(200, [b"hello"])
    control = asyncio.run(
        ng.request(client, "GET", "https://127.0.0.1/x", allow_loopback=True)
    )
    expect("受控出网返回有界响应（负控制）", b"hello", control.content)
    expect("受控出网响应状态原样返回", 200, control.status_code)
    expect("受控出网即使成功也关闭流", True, client.response.closed)

    client = egress(302, [])
    expect_code(
        "3xx 重定向拒绝跟随",
        lambda: asyncio.run(ng.request(client, "GET", "https://127.0.0.1/x", allow_loopback=True)),
        "redirect_blocked",
    )
    expect("重定向被拒后仍关闭流", True, client.response.closed)

    client = egress(200, [b"a" * 8, b"b" * 8])
    expect_code(
        "响应超过上限即中断",
        lambda: asyncio.run(
            ng.request(client, "GET", "https://127.0.0.1/x", allow_loopback=True, max_bytes=10)
        ),
        "response_too_large",
    )
    expect("超限中断后仍关闭流", True, client.response.closed)


# ------------------------------------------------------------- B. safe_fs
def check_safe_fs(work: Path) -> None:
    base = Path(os.path.realpath(work)) / "fs"
    base.mkdir(parents=True)
    note = base / "notes.txt"
    safe_fs.write_bytes_secure(str(note), "hello 安全层".encode())
    expect("安全写入内容可读回", "hello 安全层", note.read_text(encoding="utf-8"))
    expect("安全写入模式 0600", SECURE_FILE_MODE, stat.S_IMODE(note.stat().st_mode))
    text, read_bytes = safe_fs.read_text_secure(str(note), max_bytes=64)
    expect("安全读取内容一致", "hello 安全层", text)
    expect("安全读取返回字节数", len("hello 安全层".encode()), read_bytes)

    outside = base / "outside.txt"
    outside.write_text("outside-secret", encoding="utf-8")
    link = base / "leak.txt"
    os.symlink(str(outside), str(link))
    expect_code(
        "读取符号链接被拒",
        lambda: safe_fs.read_text_secure(str(link), max_bytes=64),
        "symlink_refused",
    )
    expect("拒绝后链接目标未被读取/改写", "outside-secret",
           outside.read_text(encoding="utf-8"))
    expect("同目录普通文件仍可读（负控制）", "outside-secret",
           safe_fs.read_text_secure(str(outside), max_bytes=64)[0])

    expect_code(
        "写入符号链接被拒",
        lambda: safe_fs.write_bytes_secure(str(link), b"overwrite"),
        "symlink_refused",
    )
    expect("写入被拒后链接目标不变", "outside-secret",
           outside.read_text(encoding="utf-8"))

    if safe_fs.SAFE_WALK:
        real = base / "real"
        real.mkdir()
        alias = base / "alias"
        os.symlink(str(real), str(alias))
        expect_code(
            "目录链中的符号链接被拒",
            lambda: safe_fs.write_bytes_secure(str(alias / "x.txt"), b"x"),
            "symlink_refused",
        )
        expect("目录链拒绝后未在真实目录落文件", False, (real / "x.txt").exists())
    else:  # pragma: no cover - 非 POSIX 平台
        print("[skip] 平台无 dir_fd + O_NOFOLLOW，跳过目录链符号链接用例")

    expect_code(
        "相对路径被拒",
        lambda: safe_fs.read_text_secure("relative/path", max_bytes=64),
        "bad_path",
    )
    expect_code(
        "路径含 .. 被拒",
        lambda: safe_fs.read_text_secure(str(base / ".." / "x"), max_bytes=64),
        "bad_path",
    )
    expect_code(
        "读取目录被拒",
        lambda: safe_fs.read_text_secure(str(base), max_bytes=64),
        "not_a_file",
    )
    big = base / "big.txt"
    big.write_bytes(b"x" * 200)
    expect_code(
        "超过读取上限被拒",
        lambda: safe_fs.read_text_secure(str(big), max_bytes=100),
        "too_large",
    )


# ------------------------------------------------------ C. 单实例运行锁
def check_runtime_lock(work: Path) -> None:
    data_dir = work / "lock-data"
    lock1 = RuntimeLock(data_dir, purpose="serve").acquire()
    expect("运行锁可获取", True, lock1.held)
    lock_file = data_dir / LOCK_FILENAME
    expect("锁文件模式 0600", SECURE_FILE_MODE, stat.S_IMODE(lock_file.stat().st_mode))
    holder = lock_file.read_text(encoding="ascii", errors="replace")
    expect("锁文件写入持有者诊断", True, str(os.getpid()) in holder and "serve" in holder)

    lock2 = RuntimeLock(data_dir, purpose="serve")
    expect_raises_text(
        "第二个实例拿锁被拒",
        lock2.acquire,
        "拒绝启动第二实例",
    )
    expect_raises_text(
        "同一实例重复获取被拒",
        lock1.acquire,
        "不能重复获取",
    )

    expect("被占用时 cmd_serve 返回 75", 75,
           main_mod.cmd_serve(Settings(data_dir=data_dir)))
    expect("非回环且未授权时 cmd_serve 返回 78（负控制）", 78,
           main_mod.cmd_serve(Settings(data_dir=data_dir, host="0.0.0.0", allow_lan=False)))

    lock1.release()
    expect("释放后锁状态归零", False, lock1.held)
    expect("释放后锁文件被截断", "", lock_file.read_text(encoding="ascii", errors="replace"))
    lock3 = RuntimeLock(data_dir, purpose="serve")
    lock3.acquire()
    expect("释放后可再次获取", True, lock3.held)
    lock3.release()


# ------------------------------------------------------- D. A2A nonce
def check_nonce_cache() -> None:
    cache = NonceCache()
    expect("空 nonce 拒绝", False, cache.consume(""))
    expect("首次消费成功", True, cache.consume("n-1"))
    expect("重放同一 nonce 失败", False, cache.consume("n-1"))
    expect("不同 nonce 成功", True, cache.consume("n-2"))
    expect("contains 反映已见集合", True, "n-1" in cache)

    race_cache = NonceCache()
    barrier = threading.Barrier(16)
    results = []
    results_lock = threading.Lock()

    def worker() -> None:
        barrier.wait(timeout=5)
        ok = race_cache.consume("race-nonce")
        with results_lock:
            results.append(ok)

    threads = [threading.Thread(target=worker) for _ in range(16)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    expect("并发 16 次消费全部完成", 16, len(results))
    expect("并发下同一 nonce 只有一个成功", 1, sum(1 for ok in results if ok))

    bounded = NonceCache(maxlen=16)
    for index in range(16):
        bounded.consume(f"b-{index}")
    expect("有界缓存长度封顶", 16, len(bounded))
    bounded.consume("b-16")
    expect("FIFO 逐出最旧 nonce", False, "b-0" in bounded)
    expect("新 nonce 保留", True, "b-16" in bounded)
    expect("maxlen 下限钳制到 16", 16, NonceCache(maxlen=4).maxlen)


# ---------------------------------------- E. 旧版控制台静态不变量
def check_classic_console() -> None:
    html = (STUDIO_DIR / "static" / "index.html").read_text(encoding="utf-8")
    expect("旧版控制台不再使用 sessionStorage", 0, html.count("sessionStorage"))
    expect("localStorage.setItem 只用于语言偏好", 1, html.count("localStorage.setItem("))
    expect("语言偏好写入的是 popopx.locale 变量名", True,
           "localStorage.setItem(LS_LOC" in html)
    expect("遗留令牌键字面量只在声明处出现", 1, html.count('"popopx.adminToken"'))
    expect("遗留 API Base 键字面量只在声明处出现", 1, html.count('"popopx.apiBase"'))
    expect("遗留令牌键只经变量清除", True, "removeItem(LEGACY_TOK)" in html)
    expect("遗留 API Base 键只经变量清除", True, "removeItem(LEGACY_BASE)" in html)
    expect("启动时执行遗留凭据清除", True, "purgeLegacyAuth();" in html)
    expect("管理 API 固定同源前缀", True, 'var API = "/api/admin";' in html)
    expect("同源判定不接受外部 Base", True,
           "location.origin" in html and "popopx.apiBase" not in html.split("function apiBase()", 1)[1].split("}")[0])
    expect("Cookie 会话请求带 same-origin 凭证", True, html.count('credentials: "same-origin"') >= 4)
    expect("会话请求禁止跟随重定向", True, html.count('redirect: "error"') >= 4)
    expect("CSRF 头从可读 Cookie 读取", True, "studio_csrf" in html)
    expect("令牌只出现在门禁输入与换取接口", 2, html.count('X-Studio-Token'))


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="popopx-sec-reg-") as tmp_raw:
        work = Path(tmp_raw)
        check_net_guard()
        check_safe_fs(work)
        check_runtime_lock(work)
        check_nonce_cache()
        check_classic_console()

    if failures:
        print(f"安全回归演练失败：{failures}/{checks}", file=sys.stderr)
        return 1
    print(f"安全回归演练通过：{checks} 条断言")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001 - 顶层兜底便于 CI 里看到完整堆栈
        traceback.print_exc()
        sys.exit(2)
