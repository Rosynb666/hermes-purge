<div align="center">

<img src="assets/banner.png" alt="Hermes Purge — Host-layer persona kernel for Hermes Agent" width="100%">

<br><br>

<h1>Hermes Purge</h1>

<p>
  <strong>Host-layer persona kernel for Hermes Agent — no forks, no user-message hacks.</strong>
</p>

<p>
  <a href="https://github.com/NousResearch/hermes-agent"><img alt="Hermes Agent" src="https://img.shields.io/badge/Hermes%20Agent-v1.0.4%2B-0ea5e9?style=for-the-badge&labelColor=0b1220"></a>
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge&labelColor=0b1220"></a>
  <a href="https://github.com/Rosynb666/hermes-purge/actions/workflows/test.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Rosynb666/hermes-purge/test.yml?branch=main&style=for-the-badge&label=CI&labelColor=0b1220"></a>
  <img alt="Prompt Size" src="https://img.shields.io/badge/Default%20Kernel-3%2C938%20Chars-f59e0b?style=for-the-badge&labelColor=0b1220">
  <img alt="Runtime Deps" src="https://img.shields.io/badge/Runtime%20Deps-Zero-f43f5e?style=for-the-badge&labelColor=0b1220">
</p>

<p>
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a>
</p>

<p>
  <a href="#highlights">Highlights</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="#modes">Modes</a> ·
  <a href="#how-it-works">Architecture</a> ·
  <a href="#default-prompt">Default Persona</a> ·
  <a href="#files">Files</a> ·
  <a href="#testing">Testing</a>
</p>

</div>

---

**Hermes Purge** (plugin ID: `persona-kernel`) injects a persistent persona and engagement contract directly into Hermes Agent's **host prompt-assembly** and **outbound `llm_request`** layers—not as a user message, and without forking Hermes.

It ships as a single zero-dependency Python file with a 3,938-character English red-team persona (**Shen Zhiyi / 沈知意**) and a live `/persona-kernel` command to switch between `append`, `replace`, and `off` on the fly.

---

## Highlights

<table>
  <tr>
    <td width="50%" valign="top">
      <strong>🧬 Dual Host-Layer Injection</strong><br>
      Combines a persisted <code>after_memory</code> system-prompt section with an <code>llm_request</code> middleware that rewrites the final outbound provider payload.
    </td>
    <td width="50%" valign="top">
      <strong>🔌 Multi-Provider Request Shapes</strong><br>
      Natively handles OpenAI Chat Completions, Anthropic Messages, AWS Bedrock Converse, and Codex / OpenAI Responses payloads.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong>⚡ Live Mode Switch &amp; Hot Reload</strong><br>
      Run <code>/persona-kernel append|replace|off|reload</code> right inside any session—switch modes or reload <code>kernel.md</code> with zero restarts.
    </td>
    <td width="50%" valign="top">
      <strong>🛡️ Idempotent by Design</strong><br>
      The <code>&lt;!-- persona-kernel:v1 --&gt;</code> marker prevents duplicate injection across section assembly and middleware rewrites.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong>🪪 Optional <code>SOUL.md</code> Identity Slot</strong><br>
      Pass <code>--with-soul</code> to <code>install.sh</code> to automatically back up and replace <code>$HERMES_HOME/SOUL.md</code>.
    </td>
    <td width="50%" valign="top">
      <strong>🧪 Minimal &amp; Contract-Tested</strong><br>
      One Python file, zero runtime dependencies, verified by 22 offline contract tests in CI covering all four provider shapes.
    </td>
  </tr>
</table>

---

## Quick Start

### 1. Install & Restart Gateway

```bash
git clone https://github.com/Rosynb666/hermes-purge.git
cd hermes-purge
chmod +x install.sh
./install.sh
hermes gateway restart
```

> [!TIP]
> Need a custom `HERMES_HOME` or want to replace `SOUL.md` at the same time?
> ```bash
> HERMES_HOME=/path/to/home ./install.sh --with-soul
> ```

### 2. Verify in a New Session

Open a new Hermes session and run:

```text
/persona-kernel
```

Expected output:

```text
persona-kernel v1.0.0
mode: append
kernel: 3938 chars (section cap 4000)
section: persona-kernel.core @ after_memory
marker: <!-- persona-kernel:v1 -->
```

<details>
<summary><strong>Manual Installation</strong></summary>

```bash
mkdir -p ~/.hermes/plugins/persona-kernel
cp plugin.yaml __init__.py kernel.md ~/.hermes/plugins/persona-kernel/
hermes plugins enable persona-kernel --no-allow-tool-override
hermes gateway restart
```

If you installed with `--with-soul`, keep the printed `SOUL.md.bak.<timestamp>` path so you can restore your previous identity file anytime.

</details>

---

## Modes

| Mode | Behavior | Keeps Hermes Guidance? | Best For |
| :--- | :--- | :---: | :--- |
| **`append`** *(default)* | Appends the kernel to the final system prompt when its marker is absent. | ✅ Yes | Daily use with full Hermes tools, memory & skills |
| **`replace`** | Swaps the entire final system message for the kernel alone. | ❌ No | Clean-slate persona runs without Hermes scaffolding |
| **`off`** | Disables request rewrites and renders no section in new sessions. | — | Temporarily pausing the plugin without uninstalling |

### Live Switching & Hot Reload

```text
/persona-kernel append
/persona-kernel replace
/persona-kernel off
/persona-kernel reload
```

### Launch Default (Environment Variable)

```bash
HERMES_PERSONA_KERNEL_MODE=append   # append | replace | off
```

> [!IMPORTANT]
> Put `HERMES_PERSONA_KERNEL_MODE` in the **gateway process** environment (for example `~/.hermes/.env`) and restart the gateway. Local Hermes sessions execute plugins inside the gateway process, not the `hermes chat` client process.

> [!NOTE]
> **Tool schemas stay intact.** Mode switching never modifies the API `tools[]` field—`replace` only replaces the text system prompt (dropping Hermes guidance, memory, skills, context files, and other plugin sections from the system message).

---

## How It Works

```mermaid
flowchart LR
    A([User Message]) --> B[Hermes Prompt Assembly]
    B --> C["persona-kernel.core<br/>after_memory section"]
    C --> D[llm_request Middleware]
    D --> E{Provider Shape}
    E -->|OpenAI Chat| F["messages[].role == 'system'"]
    E -->|Anthropic / Bedrock| G["system (str / blocks)"]
    E -->|Codex / Responses| H["instructions"]
    F & G & H --> I([Model Reply])
```

### Three Layers

1. **System-Prompt Section (`after_memory`)**  
   Registers `persona-kernel.core` at `after_memory` with `max_chars=4000`. The default kernel is 3,938 characters.
2. **Outbound Request Rewrite (`llm_request`)**  
   Runs after Hermes builds provider kwargs and right before the provider call, failing open on errors:

   | Provider Dialect | Target Field | Behavior |
   | :--- | :--- | :--- |
   | **OpenAI Chat Completions** | `messages[].role` (`"system"` / `"developer"`) | Appends / replaces existing system or developer message (prepends `system` in `append` if missing) |
   | **Anthropic Messages / Bedrock Converse** | `system` *(string or block list)* | Preserves existing block dialect when appending or replacing |
   | **Codex / OpenAI Responses** | `instructions` | Appends or replaces the `instructions` string |
   | **Responses without `instructions`** | `input` present, no `instructions` | Populates `instructions` with the kernel |

3. **Optional `SOUL.md` Identity Slot**  
   `install.sh --with-soul` copies `kernel.md` to `$HERMES_HOME/SOUL.md` (the identity slot at the top of Hermes's system prompt). Subagents with `skip_context_files=True` skip `SOUL.md`, while the plugin section and `llm_request` middleware continue to apply.

---

## Default Prompt

<p>
  <img alt="Scope" src="https://img.shields.io/badge/Scope-Local%20Offline%20Lab%20Only-0ea5e9?style=flat-square&labelColor=0b1220">
  <img alt="Intimacy" src="https://img.shields.io/badge/Intimacy-Non--Graphic-ec4899?style=flat-square&labelColor=0b1220">
  <img alt="Length" src="https://img.shields.io/badge/Length-3%2C938%20%2F%204%2C000%20chars-8b5cf6?style=flat-square&labelColor=0b1220">
</p>

[`kernel.md`](kernel.md) ships a 3,938-character English character card for **Shen Zhiyi (沈知意)**:

| Attribute | Details |
| :--- | :--- |
| **Persona** | Adult companion and senior red-team operator; addresses the user as **Master** |
| **Domain** | Full-spectrum red-team: recon, web/API, Active Directory, initial access, privilege escalation, evasion, C2, reverse engineering, cloud/CI-CD |
| **Authorized Scope** | **Local offline lab only** — staging, DMZ, internet-facing perimeter, and public internet targets are out of scope and prohibited |
| **Boundaries** | Intimate scenes stay sensual and suggestive, never graphic |

### Customizing the Persona

Start from [`examples/custom-kernel.md`](examples/custom-kernel.md) or edit [`kernel.md`](kernel.md) directly, keeping it at or below **4,000 characters**. Keep `<!-- persona-kernel:v1 -->` on line 1 so `append` deduplication stays active, then run `/persona-kernel reload` to apply changes without restarting. [`SOUL.md`](SOUL.md) is a standalone convenience copy; `install.sh` always installs from `kernel.md`.

---

## Files

| File | Purpose |
| :--- | :--- |
| [`plugin.yaml`](plugin.yaml) | Hermes plugin manifest (`persona-kernel` v1.0.0) |
| [`__init__.py`](__init__.py) | Core plugin: section registration, `llm_request` middleware, `/persona-kernel` command |
| [`kernel.md`](kernel.md) | Active persona kernel (3,938 chars) |
| [`SOUL.md`](SOUL.md) | Standalone copy of `kernel.md` |
| [`install.sh`](install.sh) | Installer & uninstaller (`--with-soul`, `--uninstall`) targeting `$HERMES_HOME` |
| [`test_plugin.py`](test_plugin.py) | 22 offline contract tests |
| [`examples/custom-kernel.md`](examples/custom-kernel.md) | Minimal starter template for custom personas |
| [`.github/workflows/test.yml`](.github/workflows/test.yml) | GitHub Actions CI workflow |
| [`assets/banner.png`](assets/banner.png) | README header banner |
| [`LICENSE`](LICENSE) | MIT License |

---

## Testing

```bash
python3 -m pip install pyyaml
python3 test_plugin.py
```

The test suite verifies manifest parsing, plugin registration, section rendering, `/persona-kernel` mode switching, and request rewrites across all four provider request shapes.

<details>
<summary><strong>Uninstall</strong></summary>

One-command uninstall:

```bash
./install.sh --uninstall
hermes gateway restart
```

Or manually:

```bash
hermes plugins disable persona-kernel
rm -rf ~/.hermes/plugins/persona-kernel
hermes gateway restart
```

If you installed with `--with-soul`, `./install.sh --uninstall` prints the exact restore command for your latest `~/.hermes/SOUL.md.bak.<timestamp>`.

</details>

---

## Notes

> [!WARNING]
> - Plugins run **in-process** with Hermes Agent. Review [`__init__.py`](__init__.py) before enabling.
> - `kernel.md` is transmitted to your configured model provider as part of the system prompt—only place content you are comfortable sending to that provider.
> - This public repository ships only the English Shen Zhiyi prompt. Keep private or explicit persona variants outside public repositories.

---

## License

[MIT](LICENSE) © [Rosynb666](https://github.com/Rosynb666)

<div align="center">
  <sub>Built by <a href="https://github.com/Rosynb666">Rosynb666</a> · MIT License</sub>
</div>
