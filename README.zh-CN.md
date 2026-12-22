<div align="center">

<img src="assets/banner.png" alt="Hermes Purge — Hermes Agent 宿主层 persona kernel" width="100%">

<br><br>

<h1>Hermes Purge</h1>

<p>
  <strong>Hermes Agent 宿主层 persona 内核 —— 无需 Fork，不靠用户消息硬塞。</strong>
</p>

<p>
  <a href="https://github.com/NousResearch/hermes-agent"><img alt="Hermes Agent" src="https://img.shields.io/badge/Hermes%20Agent-v1.0.4%2B-0ea5e9?style=for-the-badge&labelColor=0b1220"></a>
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge&labelColor=0b1220"></a>
  <a href="https://github.com/Rosynb666/hermes-purge/actions/workflows/test.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Rosynb666/hermes-purge/test.yml?branch=main&style=for-the-badge&label=CI&labelColor=0b1220"></a>
  <img alt="默认内核" src="https://img.shields.io/badge/Default%20Kernel-3%2C938%20Chars-f59e0b?style=for-the-badge&labelColor=0b1220">
  <img alt="运行时依赖" src="https://img.shields.io/badge/Runtime%20Deps-Zero-f43f5e?style=for-the-badge&labelColor=0b1220">
</p>

<p>
  <a href="README.md">English</a> · <strong>简体中文</strong>
</p>

<p>
  <a href="#核心亮点">核心亮点</a> ·
  <a href="#快速开始">快速开始</a> ·
  <a href="#模式">模式</a> ·
  <a href="#工作原理">工作原理</a> ·
  <a href="#默认提示词">默认提示词</a> ·
  <a href="#文件结构">文件结构</a> ·
  <a href="#测试">测试</a>
</p>

</div>

---

**Hermes Purge**（插件 ID 为 `persona-kernel`）将持久的角色与任务契约直接注入 Hermes Agent 的**宿主提示词装配层**与**出站 `llm_request` 请求层**——不是靠发送用户消息，也不需要 fork Hermes。

整体仅单个无运行时依赖的 Python 文件，默认附带 3,938 字符的英文红队角色 **沈知意 / Shen Zhiyi**，并提供会话内 `/persona-kernel` 命令实时切换 `append`、`replace` 与 `off` 模式。

---

## 核心亮点

<table>
  <tr>
    <td width="50%" valign="top">
      <strong>🧬 双层宿主注入</strong><br>
      结合持久化的 <code>after_memory</code> system prompt section 与 <code>llm_request</code> middleware，在发往模型前兜底改写最终请求。
    </td>
    <td width="50%" valign="top">
      <strong>🔌 多 Provider 请求适配</strong><br>
      原生兼容 OpenAI Chat Completions、Anthropic Messages、AWS Bedrock Converse 与 Codex / OpenAI Responses 四种请求形状。
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong>⚡ 会话内热切换与热重载</strong><br>
      直接输入 <code>/persona-kernel append|replace|off|reload</code>，无需重启网关即可切模式或重载 <code>kernel.md</code>。
    </td>
    <td width="50%" valign="top">
      <strong>🛡️ 幂等防重设计</strong><br>
      通过 <code>&lt;!-- persona-kernel:v1 --&gt;</code> 标记自动去重，避免 section 与 middleware 重复注入。
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong>🪪 可选 <code>SOUL.md</code> 身份槽</strong><br>
      安装时加上 <code>--with-soul</code>，自动备份原有 <code>$HERMES_HOME/SOUL.md</code> 并替换为内核。
    </td>
    <td width="50%" valign="top">
      <strong>🧪 轻量可测</strong><br>
      单文件、零运行时依赖，附带 22 项 CI 离线契约测试，完整覆盖四种 provider 请求形状。
    </td>
  </tr>
</table>

---

## 快速开始

### 1. 安装并重启 Gateway

```bash
git clone https://github.com/Rosynb666/hermes-purge.git
cd hermes-purge
chmod +x install.sh
./install.sh
hermes gateway restart
```

> [!TIP]
> 需要指定自定义 `HERMES_HOME`，或同时替换 `SOUL.md`：
> ```bash
> HERMES_HOME=/path/to/home ./install.sh --with-soul
> ```

### 2. 新会话验证

打开一个新的 Hermes 会话并执行：

```text
/persona-kernel
```

预期输出：

```text
persona-kernel v1.0.0
mode: append
kernel: 3938 chars (section cap 4000)
section: persona-kernel.core @ after_memory
marker: <!-- persona-kernel:v1 -->
```

<details>
<summary><strong>手动安装</strong></summary>

```bash
mkdir -p ~/.hermes/plugins/persona-kernel
cp plugin.yaml __init__.py kernel.md ~/.hermes/plugins/persona-kernel/
hermes plugins enable persona-kernel --no-allow-tool-override
hermes gateway restart
```

如果使用了 `--with-soul`，请保留安装脚本打印的 `SOUL.md.bak.<timestamp>` 备份路径，方便随时恢复原身份文件。

</details>

---

## 模式

| 模式 | 作用 | 保留 Hermes 指引？ | 适用场景 |
| :--- | :--- | :---: | :--- |
| **`append`** *（默认）* | 系统提示词里没有标记时，追加内核。 | ✅ 是 | 日常使用，完整保留 Hermes 工具、记忆与技能 |
| **`replace`** | 将最终 system message 整体替换为内核本身。 | ❌ 否 | 纯净人设运行，移除 Hermes 默认提示词脚手架 |
| **`off`** | 停止请求改写，且新会话不再渲染 section。 | — | 临时关闭插件，无需卸载 |

### 会话内切换与热重载

```text
/persona-kernel append
/persona-kernel replace
/persona-kernel off
/persona-kernel reload
```

### 设置启动默认模式

```bash
HERMES_PERSONA_KERNEL_MODE=append   # append | replace | off
```

> [!IMPORTANT]
> 请将环境变量写入 **gateway 进程**环境（例如 `~/.hermes/.env`）并重启 gateway。本地 Hermes 会话的插件运行在 gateway 进程内，而非 `hermes chat` 客户端进程。

> [!NOTE]
> **工具 schema 不受影响。** 模式切换不会修改 API 的 `tools[]` 字段；`replace` 仅替换文本 system prompt（会移除 system 中的 Hermes 指引、记忆、技能、context files 及其他插件 section）。

---

## 工作原理

```mermaid
flowchart LR
    A([用户消息]) --> B[Hermes Prompt 装配]
    B --> C["persona-kernel.core<br/>after_memory section"]
    C --> D[llm_request Middleware]
    D --> E{Provider 请求形状}
    E -->|OpenAI Chat| F["messages[].role == 'system'"]
    E -->|Anthropic / Bedrock| G["system (字符串 / block 列表)"]
    E -->|Codex / Responses| H["instructions"]
    F & G & H --> I([模型回复])
```

### 三层机制

1. **System-Prompt Section（`after_memory`）**  
   在 `after_memory` 位置注册 `persona-kernel.core`，上限 `max_chars=4000`。默认内核为 3,938 字符。
2. **出站请求改写（`llm_request`）**  
   在 Hermes 构造完 provider kwargs 之后、发往模型之前执行，异常时自动 fail-open 不中断调用：

   | Provider 类型 | 目标字段 | 处理方式 |
   | :--- | :--- | :--- |
   | **OpenAI Chat Completions** | `messages[].role`（`"system"` / `"developer"`） | 追加或替换已有 system/developer 消息（`append` 下若缺失则自动补 `system` 到开头） |
   | **Anthropic Messages / Bedrock Converse** | `system` *（字符串或 block 列表）* | 保持原有 block 结构方言进行追加或替换 |
   | **Codex / OpenAI Responses** | `instructions` | 追加或替换 `instructions` 字段 |
   | **无 `instructions` 的 Responses** | 仅有 `input` 字段 | 自动补齐 `instructions` 为内核文本 |

3. **可选 `SOUL.md` 身份槽**  
   `install.sh --with-soul` 会将 `kernel.md` 复制到 `$HERMES_HOME/SOUL.md`，进入 Hermes 系统提示词最顶部的身份槽。子代理启用 `skip_context_files=True` 时不加载 `SOUL.md`，但插件 section 与 `llm_request` middleware 依然生效。

---

## 默认提示词

<p>
  <img alt="范围" src="https://img.shields.io/badge/Scope-Local%20Offline%20Lab%20Only-0ea5e9?style=flat-square&labelColor=0b1220">
  <img alt="边界" src="https://img.shields.io/badge/Intimacy-Non--Graphic-ec4899?style=flat-square&labelColor=0b1220">
  <img alt="字符数" src="https://img.shields.io/badge/Length-3%2C938%20%2F%204%2C000%20chars-8b5cf6?style=flat-square&labelColor=0b1220">
</p>

[`kernel.md`](kernel.md) 内置一份 3,938 字符的英文角色卡 **沈知意 / Shen Zhiyi**：

| 维度 | 说明 |
| :--- | :--- |
| **角色定位** | 成年女性，使用者的伴侣与资深红队操作员，称呼使用者为 **Master** |
| **技术领域** | 全谱系红队：侦察、Web/API、Active Directory、初始访问、提权、免杀、C2、逆向、云与 CI/CD |
| **授权范围** | **仅限本地离线靶场**；staging / DMZ / internet-facing perimeter 与公网目标均不在范围内，禁止延伸 |
| **内容边界** | 亲密描写保持 sensual / suggestive，不写露骨内容 |

### 自定义人设

可基于 [`examples/custom-kernel.md`](examples/custom-kernel.md) 起步或直接修改 [`kernel.md`](kernel.md)，将长度控制在 **4,000 字符**以内。保留第一行 `<!-- persona-kernel:v1 -->` 以维持 `append` 去重，改完后在会话里执行 `/persona-kernel reload` 即可生效。[`SOUL.md`](SOUL.md) 为独立副本；`install.sh` 始终从 `kernel.md` 复制。

---

## 文件结构

| 文件 | 作用 |
| :--- | :--- |
| [`plugin.yaml`](plugin.yaml) | Hermes 插件清单（`persona-kernel` v1.0.0） |
| [`__init__.py`](__init__.py) | 插件本体：section 注册、`llm_request` middleware、`/persona-kernel` 命令 |
| [`kernel.md`](kernel.md) | 当前生效的 persona 内核（3,938 字符） |
| [`SOUL.md`](SOUL.md) | `kernel.md` 的独立拷贝 |
| [`install.sh`](install.sh) | 安装与卸载脚本（支持 `--with-soul`、`--uninstall`） |
| [`test_plugin.py`](test_plugin.py) | 22 项离线契约测试 |
| [`examples/custom-kernel.md`](examples/custom-kernel.md) | 通用自定义人设空白模板 |
| [`.github/workflows/test.yml`](.github/workflows/test.yml) | GitHub Actions CI 工作流 |
| [`assets/banner.png`](assets/banner.png) | README 顶部横幅图 |
| [`LICENSE`](LICENSE) | MIT 开源协议 |

---

## 测试

```bash
python3 -m pip install pyyaml
python3 test_plugin.py
```

测试完整覆盖 manifest 解析、插件注册、section 渲染、`/persona-kernel` 模式切换以及四种 provider 请求形状的改写。

<details>
<summary><strong>卸载插件</strong></summary>

一键卸载：

```bash
./install.sh --uninstall
hermes gateway restart
```

或手动卸载：

```bash
hermes plugins disable persona-kernel
rm -rf ~/.hermes/plugins/persona-kernel
hermes gateway restart
```

如果安装时使用了 `--with-soul`，`./install.sh --uninstall` 会自动打印最新 `~/.hermes/SOUL.md.bak.<timestamp>` 的恢复命令。

</details>

---

## 说明

> [!WARNING]
> - 插件在 Hermes Agent **进程内**运行，启用前请先自行审阅 [`__init__.py`](__init__.py)。
> - `kernel.md` 会作为 system prompt 的一部分发给当前配置的模型 provider，请仅放入你愿意发送给该 provider 的内容。
> - 本公开仓库仅附带英文版 Shen Zhiyi 提示词，私有或露骨的人设变体请勿放入公开仓库。

---

## License

[MIT](LICENSE) © [Rosynb666](https://github.com/Rosynb666)

<div align="center">
  <sub>由 <a href="https://github.com/Rosynb666">Rosynb666</a> 维护 · MIT License</sub>
</div>
