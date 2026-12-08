# swarming

Local **multi-model CLI council & parallel swarm runner** for orchestrating **OpenCode (`opencode-go/*`)**, **OpenAI Codex (`gpt-6.2-astra`)**, and **Grok** from any repository using your existing CLI subscriptions.

> Versão em Português: [README.pt-BR.md](README.pt-BR.md)

---

## Why

Different frontier and fast models have orthogonal blind spots. Instead of relying on a single model in a loop, `swarming` lets you run:
- **Multi-Model Councils (3–5 agents):** orthogonal specialist roles across Codex (`gpt-6.2-astra`), Grok (red-team), and DeepSeek (`opencode-go/deepseek-v4.1-flash`) for architecture, product, and positioning decisions.
- **Parallel Audit Swarms (20–100 agents):** bounded `asyncio.Semaphore` fan-out over cheap/fast models to surface blind spots across large specs or plans in ~1–2 minutes.

## Quickstart

```bash
python3 swarm.py \
  --config examples/council.yaml \
  --context /path/to/your/README.md \
  --out ./docs/swarm-runs/audit
```

### Example Config (`examples/council.yaml`)

```yaml
concurrency: 6
timeout_sec: 90

agents:
  - id: astra-architect
    provider: codex          # codex | grok | opencode
    effort: medium           # codex reasoning effort
    role: "Staff Software Architect evaluating simplicity and technical trade-offs"

  - id: grok-redteam
    provider: grok
    role: "Ruthless red-teamer flagging over-engineering and what to cut"

  - id: deepseek-security
    provider: opencode
    model: opencode-go/deepseek-v4.1-flash
    role: "Security and failure-mode auditor"
```

## Supported CLI Runners

| Provider | CLI Command Shape | Best For |
| :--- | :--- | :--- |
| **OpenCode Go** | `opencode run -m opencode-go/deepseek-v4.1-flash "<prompt>"` | 20–100 agent parallel audits (~8s/agent, safe at concurrency 6–12) |
| **OpenAI Codex** | `codex exec --skip-git-repo-check -c model_reasoning_effort="medium" "<prompt>"` | Deep architectural & strategic councils (3–5 specialists) |
| **Grok** | `grok --no-memory --disable-web-search --max-turns 1 --no-subagents --permission-mode dontAsk -p "<prompt>"` | Anti-hype red-teaming, scope cuts, distribution critique |

## Practical Notes
- **Bounded concurrency:** keep `concurrency` at `6–12` for OpenCode to avoid local SQLite lock contention and API rate limits.
- **Headless safety:** Grok runs with `--max-turns 1 --permission-mode dontAsk --disable-web-search` so headless batches never hang waiting on interactive tool approvals.
- **Structured outputs:** every agent writes its own `<agent-id>.md` plus a consolidated `all_results.json` in `--out`.
