#!/usr/bin/env python3
"""Reusable multi-model swarm & council runner (OpenCode DeepSeek, Codex Astra, Grok)."""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path
from typing import Any

import yaml

OPENCODE_BIN = str(Path.home() / ".local/share/mise/shims/opencode")
DEFAULT_OPENCODE_MODEL = "opencode-go/deepseek-v4.1-flash"


def build_command(agent: dict[str, Any], prompt: str) -> list[str]:
    provider = str(agent.get("provider", "opencode")).lower()
    if provider == "opencode":
        model = str(agent.get("model") or DEFAULT_OPENCODE_MODEL)
        return [OPENCODE_BIN, "run", "-m", model, prompt]
    if provider == "codex":
        effort = str(agent.get("effort") or "medium")
        return [
            "codex",
            "exec",
            "--skip-git-repo-check",
            "-c",
            f'model_reasoning_effort="{effort}"',
            prompt,
        ]
    if provider == "grok":
        return [
            "grok",
            "--no-memory",
            "--disable-web-search",
            "--max-turns",
            "1",
            "--no-subagents",
            "--permission-mode",
            "dontAsk",
            "-p",
            f"Não use ferramentas — responda diretamente em texto puro.\n\n{prompt}",
        ]
    raise ValueError(f"Unsupported provider: {provider}")


async def run_agent(
    sem: asyncio.Semaphore,
    agent: dict[str, Any],
    context_text: str,
    out_dir: Path,
    timeout_sec: int,
) -> dict[str, Any]:
    agent_id = str(agent["id"])
    role = str(agent["role"])
    instructions = str(
        agent.get("instructions")
        or (
            "Responda em português, objetivo (máx 120 palavras), sem elogios, em 3 bullets:\n"
            "- **Ponto cego / risco:** ...\n"
            "- **Upgrade não-óbvio:** ...\n"
            "- **Corte / pare de fazer:** ..."
        )
    )
    prompt = f"PAPEL: {role}\n\nCONTEXTO:\n{context_text}\n\n{instructions}"
    cmd = build_command(agent, prompt)

    async with sem:
        t0 = time.monotonic()
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout_sec)
            elapsed = round(time.monotonic() - t0, 1)
            text = stdout.decode("utf-8", errors="replace").strip()
            err = stderr.decode("utf-8", errors="replace").strip()
            ok = proc.returncode == 0 and bool(text)
        except asyncio.TimeoutError:
            proc.kill()
            elapsed = round(time.monotonic() - t0, 1)
            text, err, ok = "", "timeout", False

        (out_dir / f"{agent_id}.md").write_text(
            f"# {agent_id} ({agent.get('provider')}) — {role}\n\n{text or f'ERROR: {err}'}\n",
            encoding="utf-8",
        )
        print(f"[{'OK' if ok else 'FAIL'}] {agent_id} ({agent.get('provider')}, {elapsed}s)", flush=True)
        return {
            "id": agent_id,
            "provider": agent.get("provider"),
            "role": role,
            "ok": ok,
            "elapsed": elapsed,
            "text": text,
            "err": err,
        }


async def run_swarm(config_path: Path, context_path: Path, out_dir: Path) -> None:
    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    context_text = context_path.read_text(encoding="utf-8")[:12000]
    concurrency = int(cfg.get("concurrency", 6))
    timeout_sec = int(cfg.get("timeout_sec", 90))
    agents = cfg.get("agents") or []

    out_dir.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(concurrency)
    t0 = time.monotonic()
    results = await asyncio.gather(
        *(run_agent(sem, a, context_text, out_dir, timeout_sec) for a in agents)
    )
    total_s = round(time.monotonic() - t0, 1)
    ok_count = sum(1 for r in results if r["ok"])
    (out_dir / "all_results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nDONE: {ok_count}/{len(results)} succeeded in {total_s}s -> {out_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-model swarm runner (OpenCode, Codex Astra, Grok)")
    parser.add_argument("--config", required=True, type=Path, help="YAML config with agents list")
    parser.add_argument("--context", required=True, type=Path, help="Markdown/text context file")
    parser.add_argument("--out", required=True, type=Path, help="Output directory for agent reports")
    args = parser.parse_args()
    asyncio.run(run_swarm(args.config, args.context, args.out))


if __name__ == "__main__":
    main()
