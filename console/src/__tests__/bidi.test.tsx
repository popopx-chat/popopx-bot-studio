/// <reference types="vite/client" />
import { describe, expect, it } from "vitest";
import { render } from "@testing-library/react";
import StatusCapsule from "../StatusCapsule";
import { KV } from "../ui";
import type { OverviewResponse, StatusResponse } from "../types";

// 组件源码以原始文本形式打进来做静态普查（本工程无 Node 类型，不用 fs）。
// CSS 的 direction/unicode-bidi 不在单测里做文本匹配（Vitest 会把 CSS 置空）；
// 运行时计算样式由 studio/tests/narrow_layout_check.mjs 对每个样本逐条断言。
const SOURCES = import.meta.glob("../*.tsx", {
  query: "?raw", import: "default", eager: true,
}) as Record<string, string>;

const OVERVIEW = {
  host: "127.0.0.1",
  port: 8090,
  version: "1.2.0",
  loopback_only: true,
  cli_present: false,
  running: 0,
  bots: { total: 0 },
  messages: { incoming: 0, outgoing: 0 },
} as unknown as OverviewResponse;

const STATUS = { schema_version: 15 } as unknown as StatusResponse;

const t = (key: string, fallback?: string) => fallback || key;

describe("bidi isolation (A-20)", () => {
  it("marks every KV value dir=auto", () => {
    const { container } = render(
      <KV
        items={[
          { label: "Data dir", value: "/Users/operator/popopx-studio" },
          { label: "SMP", value: "https://smp1.popopx.im/a#key?c=1" },
          { label: "Token", value: "8f3a…c921" },
        ]}
      />,
    );
    const values = [...container.querySelectorAll("dd")];
    expect(values).toHaveLength(3);
    for (const node of values) expect(node.getAttribute("dir")).toBe("auto");
  });

  it("marks capsule mono parts dir=auto", () => {
    const { container } = render(
      <StatusCapsule overview={OVERVIEW} status={STATUS} t={t} />,
    );
    const mono = [...container.querySelectorAll(".lg-mono")];
    expect(mono.length).toBeGreaterThanOrEqual(3);
    for (const node of mono) expect(node.getAttribute("dir")).toBe("auto");
  });

  it("keeps every lg-mono source node dir=auto", () => {
    const offenders: string[] = [];
    let total = 0;
    for (const [file, source] of Object.entries(SOURCES)) {
      for (const match of source.matchAll(/<[a-zA-Z][^>]*className="[^"]*lg-mono[^"]*"[^>]*>/g)) {
        total += 1;
        if (!match[0].includes('dir="auto"')) offenders.push(`${file}: ${match[0].slice(0, 90)}`);
      }
    }
    expect(total).toBeGreaterThanOrEqual(12);
    expect(offenders).toEqual([]);
  });
});
