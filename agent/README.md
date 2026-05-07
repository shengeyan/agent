# 多 Agent 协作代码程序与项目申请说明

## 项目名称

**Multi-Agent Collaboration Demo**

## 一句话介绍

这是一个可运行的多智能体协作原型：它将一个模糊目标拆解给多个专业 agent，通过共享工作区完成需求分析、方案设计、实现规划、质量评审和申请文案生成，最后输出可追踪的协作 transcript 与完整中文申请材料。

## 申请表达

我关注的不只是“让 AI 回答一个问题”，而是让 AI 以多个专业角色协作完成一个真实任务。这个项目展示了一个轻量但完整的多 agent 工作流：用户输入目标后，系统会让需求分析 agent 明确验收标准，让架构 agent 设计协作拓扑，让实现 agent 生成落地方案，让评审 agent 检查质量并推动修订，最后由写作 agent 生成适合提交的申请文案。

它体现了我对 AI 应用的理解：未来的 AI 产品会从单次对话，走向可追踪、可复盘、可迭代的工作流。每个 agent 都有自己的职责边界，所有消息和产物都保存在共享工作区中，因此用户不仅能看到最终答案，还能看到系统是如何一步步得出结果的。

## 项目解决的问题

很多 AI 应用看起来像“一个大模型一次性输出结果”，但真实工作往往需要多个阶段：理解需求、提出方案、执行、检查、修改和交付。如果把这些步骤都塞进一个提示词，结果容易不可控，也难以解释。

这个项目把复杂任务拆成多个 agent，并通过 `SharedWorkspace` 统一管理消息和产物，让协作过程更清楚：

- 需求被显式分析，而不是直接跳到答案。
- 架构、实现和评审由不同角色完成，降低遗漏风险。
- 评审结果会推动修订，形成质量闭环。
- 最终报告包含 transcript，方便展示系统的思考与协作过程。

## Agent 分工

| Agent | 职责 |
| --- | --- |
| `CoordinatorAgent` | 编排整个协作流程，推进回合，判断是否需要返工 |
| `RequirementAnalystAgent` | 分析用户目标，提取关键需求和验收标准 |
| `SolutionArchitectAgent` | 设计 agent 拓扑、共享记忆和消息协议 |
| `ImplementationAgent` | 生成可落地的实现方案和扩展路径 |
| `ReviewAgent` | 对方案进行质量评审，输出分数与修订建议 |
| `ProposalWriterAgent` | 汇总所有产物，生成项目申请文案 |

## 技术架构

```mermaid
flowchart TD
    U["User Objective"] --> C["CoordinatorAgent"]
    C --> A["RequirementAnalystAgent"]
    A --> W["SharedWorkspace"]
    C --> S["SolutionArchitectAgent"]
    S --> W
    C --> I["ImplementationAgent"]
    I --> W
    C --> R["ReviewAgent"]
    R --> W
    R -->|score below gate| I
    C --> P["ProposalWriterAgent"]
    P --> W
    W --> O["Markdown Report + Transcript"]
```

核心数据结构：

- `Message`：记录 agent 之间的通信，包括发送方、接收方、消息类型、内容和回合。
- `Artifact`：记录每个阶段的产物，并支持版本号。
- `SharedWorkspace`：共享黑板，承担消息总线、记忆仓库和产物管理。
- `CoordinatorAgent`：质量门禁控制者，评审分数低于阈值时触发修订。

## 运行方式

项目没有第三方依赖，只需要 Python 3。

```bash
python multi_agent_collab.py
```

也可以传入自己的申请目标：

```bash
python multi_agent_collab.py "帮我生成一个多 agent 协作的代码程序，以及详细的描述"
```

保存 Markdown 报告：

```bash
python multi_agent_collab.py "多 agent 项目申请材料" --save project_report.md
```

输出结构化 JSON：

```bash
python multi_agent_collab.py "多 agent 项目申请材料" --json
```

## 可展示亮点

- **可运行**：不是静态描述，执行脚本即可看到多 agent 协作过程。
- **可解释**：输出包含完整 transcript，能追踪每个 agent 做了什么。
- **可迭代**：ReviewAgent 可以触发修订流程，展示质量闭环。
- **可扩展**：目前用规则逻辑模拟 agent，未来可以把每个 agent 替换为真实 LLM 调用。
- **低门槛**：零依赖，适合申请、面试或 demo 环境快速展示。

## 后续扩展方向

1. 接入真实 LLM：为每个 agent 配置不同 system prompt 和工具权限。
2. 增加工具 agent：例如代码执行、网页检索、测试运行、浏览器截图。
3. 持久化共享记忆：将 `SharedWorkspace` 存入 SQLite 或 PostgreSQL。
4. 增加前端界面：可视化展示 agent 通信流、产物版本和评审分数。
5. 增加人工反馈：允许用户在评审回合中插入意见，让系统继续修订。

## 可直接提交的申请描述

我做了一个多 Agent 协作代码生成与评审系统，用来展示 AI 如何从单轮问答升级为可追踪、可迭代的任务工作流。用户只需要输入一个目标，系统会自动启动多个角色：需求分析 Agent 负责理解目标，架构 Agent 负责设计协作结构，实现 Agent 负责形成落地方案，评审 Agent 负责检查质量并提出修订建议，最后由写作 Agent 生成完整申请文案。

这个项目的重点不是复杂依赖，而是清晰的 AI 产品思维：每个 Agent 都有明确职责，所有消息和阶段产物都进入共享工作区，最终输出包含完整 transcript。这样用户不仅能看到结果，也能看到结果是如何被多个智能体共同推进出来的。

我相信 AI 应用的价值不只是生成内容，而是帮助人把复杂目标拆解、执行、评审并交付。我也希望继续探索更真实的多智能体产品形态，例如接入代码执行工具、浏览器工具、数据库记忆和人工反馈，让 AI agent 成为真正能协作完成任务的工作伙伴。
