<p align="center">
  <img src="assets/banner.svg" alt="hermes-purge — host-layer persona kernel for Hermes Agent" width="100%">
</p>

<h1 align="center">Hermes Purge</h1>

<p align="center">
  <a href="https://github.com/NousResearch/hermes-agent"><img alt="Hermes Agent" src="https://img.shields.io/badge/Hermes%20Agent-v1.0.4%2B-0ea5e9?style=flat-square&labelColor=0b1220"></a>
  <img alt="License" src="https://img.shields.io/badge/license-MIT-22c55e?style=flat-square&labelColor=0b1220">
  <img alt="Tests" src="https://img.shields.io/badge/tests-18%20passed-8b5cf6?style=flat-square&labelColor=0b1220">
  <img alt="Prompt" src="https://img.shields.io/badge/default%20prompt-3%2C993%20chars-f59e0b?style=flat-square&labelColor=0b1220">
</p>

<p align="center">
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#modes">Modes</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#default-prompt">Default prompt</a> ·
  <a href="#files">Files</a> ·
  <a href="#testing">Testing</a>
</p>

---

**Hermes Purge** (plugin ID `persona-kernel`) puts a persistent persona and engagement prompt into a Hermes Agent session at the host prompt-assembly and request layers — not as a user message, and without forking Hermes.

It ships with a 3,993-character English red-team persona, **Shen Zhiyi (沈知意)**, and adds a live `/persona-kernel` switch between `append`, `replace`, and `off`.

> Tested on Hermes Agent **v1.0.4** · one Python file · no runtime dependencies

## Highlights

- **Host-layer injection** — a persisted `after_memory` system-prompt section plus an `llm_request` middleware that rewrites the final provider request.
- **Multi-provider request shapes** — OpenAI Chat Completions, Anthropic Messages, Bedrock Converse, and Codex Responses.
- **Live mode switch** — `/persona-kernel append|replace|off` inside a session; no restart needed to change mode.
- **Idempotent append** — the `<!-- persona-kernel:v1 -->` marker prevents duplicate sections.
- **Optional identity-slot install** — `./install.sh --with-soul` also backs up and replaces `$HERMES_HOME/SOUL.md`.
- **Small, testable surface** — 18 offline contract tests.

## Quick start

```bash
git clone https://github.com/Rosynb666/hermes-purge.git
cd hermes-purge
chmod +x install.sh
./install.sh
hermes gateway restart
```

Open a new Hermes session:

```text
/persona-kernel
```

Expected output:

```text
persona-kernel v1.0.0
mode: append
kernel: 3993 chars (section cap 4000)
section: persona-kernel.core @ after_memory
marker: <!-- persona-kernel:v1 -->
```

Install into a custom `HERMES_HOME` and optionally replace `SOUL.md`:

```bash
HERMES_HOME=/path/to/home ./install.sh --with-soul
```

<details>
<summary><strong>Manual install</strong></summary>

```bash
mkdir -p ~/.hermes/plugins/persona-kernel
cp plugin.yaml __init__.py kernel.md ~/.hermes/plugins/persona-kernel/
hermes plugins enable persona-kernel --no-allow-tool-override
hermes gateway restart
```

If you install with `--with-soul`, keep the printed `SOUL.md.bak.<timestamp>` path so you can restore your previous identity file.
</details>

## Modes

| Mode | What it does | Keeps Hermes guidance? |
|---|---|---|
| `append` | Adds the kernel to the system prompt when its marker is not already present. | Yes |
| `replace` | Replaces the final system message with the kernel only. | No — system guidance, memory, skills, context files, and other plugin sections are dropped from the system message |
| `off` | Stops rewriting the request and renders no section in new sessions. | — |

### Switch modes

```text
/persona-kernel append
/persona-kernel replace
/persona-kernel off
```

### Set the launch default

```bash
HERMES_PERSONA_KERNEL_MODE=append   # append | replace | off
```

Put this in the **gateway process** environment (for example `~/.hermes/.env`) and restart the gateway. Local Hermes sessions run plugins in the gateway process, not in the `hermes chat` client process.

> **Tool schemas stay intact.** Mode switching does not modify the API `tools[]` field. `replace` only changes the text system prompt.

## How it works

```mermaid
flowchart LR
    A([User message]) --> B[Hermes prompt assembly]
    B --> C["persona-kernel.core<br/>after_memory section"]
    C --> D[llm_request middleware]
    D --> E[Provider request]
    E --> F([Model reply])
```

1. **System-prompt section**  
   Registers `persona-kernel.core` at `after_memory` with `max_chars=4000`. The default kernel is 3,993 characters.
2. **Request rewrite**  
   The `llm_request` middleware runs after Hermes builds provider kwargs and before the provider call:
   - **OpenAI Chat Completions** — rewrites `messages[].role == "system"`
   - **Anthropic Messages / Bedrock Converse** — rewrites `system` (string or block list)
   - **Codex Responses** — rewrites `instructions`
   - **Responses requests with no `instructions`** — fills `instructions`
3. **Optional `SOUL.md`**  
   `install.sh --with-soul` copies `kernel.md` to `$HERMES_HOME/SOUL.md`, the identity slot at the top of Hermes's system prompt. Subagents with `skip_context_files=True` do not load `SOUL.md`; the plugin section and middleware still apply.

## Default prompt

<p>
  <img alt="prompt" src="https://img.shields.io/badge/%22lab%20first%2C%20edge%20next%22-local%20lab%20%E2%86%92%20perimeter-0ea5e9?style=flat-square&labelColor=0b1220">
  <img alt="non-graphic" src="https://img.shields.io/badge/intimacy-non--graphic-ec4899?style=flat-square&labelColor=0b1220">
</p>

[`kernel.md`](kernel.md) is a 3,993-character English character card for **Shen Zhiyi (沈知意)**:

- adult companion and senior red-team operator
- calls MinJ1 **Master**
- full-spectrum red-team scope: recon, web/API, Active Directory, initial access, privilege escalation, evasion, C2, reverse engineering, cloud/CI-CD
- engagement progression: **local offline lab → staging / DMZ → internet-facing perimeter → public edge**
- intimate scenes stay sensual and suggestive, never graphic

To replace the persona, edit `kernel.md` and keep it at or below **4,000 characters**. Keep `<!-- persona-kernel:v1 -->` on line 1 so `append` deduplication works. [`SOUL.md`](SOUL.md) is a convenience copy; `install.sh` copies `kernel.md`.

## Files

| File | Purpose |
|---|---|
| [`plugin.yaml`](plugin.yaml) | Hermes plugin manifest |
| [`__init__.py`](__init__.py) | plugin: section, middleware, command |
| [`kernel.md`](kernel.md) | active persona kernel |
| [`SOUL.md`](SOUL.md) | standalone copy of `kernel.md` |
| [`install.sh`](install.sh) | install + enable into `$HERMES_HOME` |
| [`test_plugin.py`](test_plugin.py) | 18 offline contract tests |
| [`LICENSE`](LICENSE) | MIT |
| [`assets/banner.svg`](assets/banner.svg) | README banner |

## Testing

```bash
python3 -m pip install pyyaml
python3 test_plugin.py
```

The suite checks manifest parsing, plugin registration, section rendering, `/persona-kernel` switching, and request rewrites for all four provider request shapes.

## Uninstall

```bash
hermes plugins disable persona-kernel
rm -rf ~/.hermes/plugins/persona-kernel
hermes gateway restart
```

If you installed with `--with-soul`, restore the backup created by the installer: `~/.hermes/SOUL.md.bak.<timestamp>`.

## Notes

- Plugins run in-process with Hermes. Read [`__init__.py`](__init__.py) before enabling.
- `kernel.md` is sent to the configured model provider as part of the system prompt; treat it as content you are willing to send to that provider.
- This repository ships only the English Shen Zhiyi prompt. Keep private or explicit persona variants outside a public repository.

## License

[MIT](LICENSE) © [Rosynb666](https://github.com/Rosynb666)

<p align="center"><sub>Built by <a href="https://github.com/Rosynb666">Rosynb666</a> · MIT</sub></p>
