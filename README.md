# swarming — Guia & Runner Multi-Modelo Local (Gemini · GPT/Astra · OpenCode · Grok)

Referência prática e reutilizável para orquestrar **conselhos multi-modelo** e **swarms paralelos (10–50 agentes)** a partir de qualquer projeto em `~/code/`, aproveitando as cotas já instaladas nesta máquina (monitoradas em tempo real na barra do Omarchy via `~/.config/omarchy/bar/scripts/gemini-limits`).

---

## 1. Matriz Rápida de Modelos & Comandos Exatos (Testados nesta Máquina)

| Provedor / CLI | Binário correto | Modelo principal | Melhor uso | Comando headless testado |
| :--- | :--- | :--- | :--- | :--- |
| **OpenCode Go** | `~/.local/share/mise/shims/opencode` | `opencode-go/deepseek-v4.1-flash` (`deepseek-v4-pro`, `qwen3.8-max`, `kimi-k3.1-pro`, `glm-5.4`) | **Swarms massivos (20–50 agentes)**, red-teaming amplo por personas, auditorias paralelas (~8s/agente) | `~/.local/share/mise/shims/opencode run -m opencode-go/deepseek-v4.1-flash "<prompt>"` |
| **GPT / Codex** | `codex` | `gpt-6.2-astra` | **Conselho estratégico (3–5 especialistas)**, decisões arquiteturais, trade-offs profundos | `codex exec --skip-git-repo-check -c model_reasoning_effort="medium" "<prompt>"` |
| **Grok** | `grok` | Grok (SuperGrok) | **Corte editorial implacável**, red-team anti-hype, dinâmica de X/distribuição, detectar over-engineering | `grok --no-memory --disable-web-search --max-turns 1 --no-subagents --permission-mode dontAsk -p "<prompt>"` |
| **Gemini / Antigravity** | `agy` / `gemini` | Gemini 4 Neon / Pro | **Coordenação geral**, execução de ferramentas (browser/arquivos/código) e síntese final do conselho | Nativo na sessão Antigravity (ou `gemini -p "<prompt>"` via CLI) |

---

## 2. Armadilhas Reais Já Resolvidas (Leia Antes de Rodar)

1. **OpenCode — dois binários no `PATH`:**
   - `~/.opencode/bin/opencode` é um binário antigo que falha com `Database is not empty and has no session table`.
   - **Sempre use** `~/.local/share/mise/shims/opencode` (instalado via `mise`).
   - Liste modelos atualizados com: `~/.local/share/mise/shims/opencode models`.
2. **Grok — travamento em modo headless:**
   - Sem `--max-turns 1 --permission-mode dontAsk --disable-web-search`, o Grok pode tentar chamar ferramentas/MCP e ficar travado aguardando aprovação em background.
   - Sempre passe `--no-memory --disable-web-search --max-turns 1 --no-subagents --permission-mode dontAsk -p "..."` para respostas puras em 10–15s.
3. **Codex (`gpt-6.2-astra`) — tempo de raciocínio:**
   - O padrão `xhigh` pode levar 1–2 min por chamada. Para conselhos paralelos rápidos (15–22s), passe `-c model_reasoning_effort="medium"`.
   - Fora de repos git, passe `--skip-git-repo-check`.
4. **Concorrência segura em swarms:**
   - Para 20–50 agentes no OpenCode (`deepseek-v4.1-flash`), use `CONCURRENCY = 6` a `8` (evita lock no SQLite do OpenCode e rate limit).
   - Para Codex (`gpt-6.2-astra`), rode 3–5 instâncias em paralelo.

---

## 3. Padrões de Orquestração Recomendados

### Padrão A — Conselho Multi-Modelo (Alta Qualidade, Baixo Ruído)
Ideal para decisões de produto, arquitetura, posicionamento ou revisão crítica:
- **3× Astra (`gpt-6.2-astra`)** com papéis ortogonais (ex.: *Arquitetura/Produto*, *Estratégia/Negócio*, *Distribuição/UX*).
- **1× Grok** como *Red-Teamer implacável* (o que cortar, onde há hype ou over-engineering).
- **1× Gemini (Coordenador)** para cruzar divergências, eliminar redundâncias e transformar em plano executável.

### Padrão B — Swarm Massivo de Auditoria (20–40× DeepSeek via OpenCode)
Ideal para validar planos completos, specs, código ou riscos de ponta a ponta:
- Divida em **6–8 clusters** de 4–5 personas ultra-específicas (nunca 40 cópias do mesmo prompt!).
- Force formato curto e estruturado (ex.: máx. 90 palavras: **1 Ponto cego**, **1 Upgrade não-óbvio**, **1 Corte**).
- Salve cada saída em `<projeto>/docs/swarm-runs/<data>/` e sintetize apenas o consenso forte + outliers brilhantes.

---

## 4. Runner Reutilizável (`swarm.py`)

Use o script genérico [swarm.py](swarm.py) em qualquer projeto de `~/code/`:

```bash
# Rodar um conselho misto (Astra + Grok + DeepSeek) a partir de um YAML
python3 ~/code/swarming/swarm.py \
  --config ~/code/swarming/examples/council.yaml \
  --context /caminho/do/seu/README.md \
  --out ./docs/swarm-runs/meu-audit
```

### Estrutura do YAML de entrada
```yaml
concurrency: 6
timeout_sec: 90
agents:
  - id: astra-architect
    provider: codex          # codex | grok | opencode
    effort: medium           # apenas para codex
    role: "Staff Architect revisando trade-offs técnicos"
  - id: grok-redteam
    provider: grok
    role: "Red-teamer implacável apontando over-engineering e o que cortar"
  - id: ds-security
    provider: opencode
    model: opencode-go/deepseek-v4.1-flash
    role: "Auditor de segurança e privacidade"
```
