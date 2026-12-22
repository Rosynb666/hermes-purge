<p align="center">
  <img src="assets/banner.svg" alt="hermes-purge — Hermes Agent 宿主层 persona kernel" width="100%">
</p>

<h1 align="center">Hermes Purge</h1>

<p align="center">
  <a href="https://github.com/NousResearch/hermes-agent"><img alt="Hermes Agent" src="https://img.shields.io/badge/Hermes%20Agent-v1.0.4%2B-0ea5e9?style=flat-square&labelColor=0b1220"></a>
  <img alt="License" src="https://img.shields.io/badge/license-MIT-22c55e?style=flat-square&labelColor=0b1220">
  <img alt="Tests" src="https://img.shields.io/badge/tests-18%20passed-8b5cf6?style=flat-square&labelColor=0b1220">
  <img alt="Prompt" src="https://img.shields.io/badge/default%20prompt-3%2C993%20chars-f59e0b?style=flat-square&labelColor=0b1220">
</p>

<p align="center">
  <a href="README.md">English</a> · <strong>简体中文</strong>
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> ·
  <a href="#模式">模式</a> ·
  <a href="#工作原理">工作原理</a> ·
  <a href="#默认提示词">默认提示词</a> ·
  <a href="#文件">文件</a> ·
  <a href="#测试">测试</a>
</p>

---

**Hermes Purge**（插件 ID 仍是 `persona-kernel`）把持久的角色与任务提示写进 Hermes Agent 的宿主提示词装配层和请求层——不是发一条用户消息，也不需要 fork Hermes。

默认附带一份 3,993 字符的英文红队 persona **沈知意 / Shen Zhiyi**，并提供会话内 `/persona-kernel` 命令在 `append`、`replace`、`off` 三种模式之间切换。

> 已在 Hermes Agent **v1.0.4** 上测试 · 单个 Python 文件 · 无运行时依赖

## 亮点

- **宿主层注入** — 持久化的 `after_memory` system prompt section，加上一个在 provider 调用前重写最终请求的 `llm_request` middleware。
- **多 provider 请求形状** — OpenAI Chat Completions、Anthropic Messages、Bedrock Converse、Codex Responses。
- **会话内热切换** — `/persona-kernel append|replace|off`，不用重启即可切模式。
- **幂等 append** — `<!-- persona-kernel:v1 -->` 标记防止重复注入。
- **可选身份槽安装** — `./install.sh --with-soul` 会备份并替换 `$HERMES_HOME/SOUL.md`。
- **小而可测** — 18 项离线契约测试。

## 快速开始

```bash
git clone https://github.com/Rosynb666/hermes-purge.git
cd hermes-purge
chmod +x install.sh
./install.sh
hermes gateway restart
```

新开一个 Hermes 会话：

```text
/persona-kernel
```

预期输出：

```text
persona-kernel v1.0.0
mode: append
kernel: 3993 chars (section cap 4000)
section: persona-kernel.core @ after_memory
marker: <!-- persona-kernel:v1 -->
```

指定 `HERMES_HOME`，或同时替换 `SOUL.md`：

```bash
HERMES_HOME=/path/to/home ./install.sh --with-soul
```

<details>
<summary><strong>手动安装</strong></summary>

```bash
mkdir -p ~/.hermes/plugins/persona-kernel
cp plugin.yaml __init__.py kernel.md ~/.hermes/plugins/persona-kernel/
hermes plugins enable persona-kernel --no-allow-tool-override
hermes gateway restart
```

如果用了 `--with-soul`，安装脚本会打印 `SOUL.md.bak.<timestamp>` 备份路径。
</details>

## 模式

| 模式 | 做什么 | 保留 Hermes 指引？ |
|---|---|---|
| `append` | 系统提示词里没有标记时，追加内核。 | 是 |
| `replace` | 最终 system message 换成内核本身。 | 否——system 里的 Hermes 指引、记忆、技能、context files 和其他插件 section 会被拿掉 |
| `off` | 停止改写；新会话不渲染 section。 | — |

### 切换模式

```text
/persona-kernel append
/persona-kernel replace
/persona-kernel off
```

### 设置启动默认模式

```bash
HERMES_PERSONA_KERNEL_MODE=append   # append | replace | off
```

写进 **gateway 进程**的环境（例如 `~/.hermes/.env`）后重启 gateway。本地 Hermes 会话的插件跑在 gateway 进程里，不是 `hermes chat` 客户端进程。

> **工具 schema 不受影响。** 模式切换不改 API 的 `tools[]` 字段；`replace` 只改文本 system prompt。

## 工作原理

```mermaid
flowchart LR
    A([用户消息]) --> B[Hermes prompt 装配]
    B --> C["persona-kernel.core<br/>after_memory section"]
    C --> D[llm_request middleware]
    D --> E[Provider 请求]
    E --> F([模型回复])
```

1. **System-prompt section**  
   注册 `persona-kernel.core`，位置 `after_memory`，`max_chars=4000`。默认内核 3,993 字符。
2. **Request rewrite**  
   `llm_request` middleware 在 Hermes 构造 provider kwargs 之后、调用 provider 之前运行：
   - **OpenAI Chat Completions** — 改 `messages[].role == "system"`
   - **Anthropic Messages / Bedrock Converse** — 改 `system`（字符串或 block list）
   - **Codex Responses** — 改 `instructions`
   - **只有 `input`、没有 `instructions`** — 补 `instructions`
3. **可选 `SOUL.md`**  
   `install.sh --with-soul` 把 `kernel.md` 复制到 `$HERMES_HOME/SOUL.md`，进入 Hermes 系统提示词最前面的身份槽。子代理 `skip_context_files=True` 时不读 SOUL；插件 section 和 middleware 仍然生效。

## 默认提示词

[`kernel.md`](kernel.md) 是一份 3,993 字符的英文角色卡，角色是 **沈知意 / Shen Zhiyi**：

- 成年女性，MinJ1 的伴侣和资深红队操作员
- 叫 MinJ1 **Master**
- 全谱系红队：侦察、Web/API、Active Directory、初始访问、提权、免杀、C2、逆向、云与 CI/CD
- 推进方式 **lab first, edge next**：本地离线靶场 → staging / DMZ → internet-facing perimeter → public edge
- 亲密描写保持 sensual / suggestive，不写露骨内容

换人设只需改 `kernel.md`，保持在 **4,000 字符**以内。想继续用 `append` 去重，保留第一行 `<!-- persona-kernel:v1 -->`。`SOUL.md` 是独立拷贝；`install.sh` 复制的是 `kernel.md`。

## 文件

| 文件 | 作用 |
|---|---|
| [`plugin.yaml`](plugin.yaml) | Hermes 插件清单 |
| [`__init__.py`](__init__.py) | 插件本体：section、middleware、命令 |
| [`kernel.md`](kernel.md) | 当前 persona 内核 |
| [`SOUL.md`](SOUL.md) | `kernel.md` 的独立拷贝 |
| [`install.sh`](install.sh) | 安装并启用插件 |
| [`test_plugin.py`](test_plugin.py) | 18 项离线契约测试 |
| [`LICENSE`](LICENSE) | MIT |
| [`assets/banner.svg`](assets/banner.svg) | README 横幅图 |

## 测试

```bash
python3 -m pip install pyyaml
python3 test_plugin.py
```

测试覆盖 manifest 解析、插件注册、section 渲染、`/persona-kernel` 切换，以及四种 provider 请求形状的改写。

## 卸载

```bash
hermes plugins disable persona-kernel
rm -rf ~/.hermes/plugins/persona-kernel
hermes gateway restart
```

如果安装时用了 `--with-soul`，从 `~/.hermes/SOUL.md.bak.<timestamp>` 恢复原 SOUL。

## 说明

- 插件在 Hermes 进程内运行，启用前请自己读 [`__init__.py`](__init__.py)。
- `kernel.md` 会作为 system prompt 的一部分发给当前配置的模型 provider；放进去的内容就是会发给 provider 的内容。
- 这个公开仓库只附带英文 Shen Zhiyi 提示词。私有的、露骨的人设版本不要放进公开仓库。

## License

[MIT](LICENSE) © [Rosynb666](https://github.com/Rosynb666)

<p align="center"><sub>由 <a href="https://github.com/Rosynb666">Rosynb666</a> 维护 · MIT</sub></p>
