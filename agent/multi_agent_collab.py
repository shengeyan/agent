from __future__ import annotations

import argparse
import json
import re
import textwrap
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional


@dataclass
class Message:
    sender: str
    receiver: str
    kind: str
    content: str
    round_id: int
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))


@dataclass
class Artifact:
    name: str
    owner: str
    content: str
    version: int = 1
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))


class SharedWorkspace:
    """A blackboard-style workspace shared by all agents."""

    def __init__(self, objective: str) -> None:
        self.context: Dict[str, str] = {"objective": objective}
        self.messages: List[Message] = []
        self.artifacts: Dict[str, Artifact] = {}
        self.round_id = 0

    def next_round(self) -> int:
        self.round_id += 1
        return self.round_id

    def post(self, sender: str, receiver: str, kind: str, content: str) -> None:
        self.messages.append(
            Message(
                sender=sender,
                receiver=receiver,
                kind=kind,
                content=content.strip(),
                round_id=self.round_id,
            )
        )

    def save_artifact(self, name: str, owner: str, content: str) -> None:
        current = self.artifacts.get(name)
        version = 1 if current is None else current.version + 1
        self.artifacts[name] = Artifact(
            name=name,
            owner=owner,
            content=content.strip(),
            version=version,
        )

    def get_artifact(self, name: str) -> Optional[Artifact]:
        return self.artifacts.get(name)

    def require_artifact(self, name: str) -> Artifact:
        artifact = self.get_artifact(name)
        if artifact is None:
            raise RuntimeError(f"Missing artifact: {name}")
        return artifact

    def transcript_markdown(self) -> str:
        rows = []
        for message in self.messages:
            rows.append(
                f"- R{message.round_id} [{message.kind}] "
                f"{message.sender} -> {message.receiver}: {message.content}"
            )
        return "\n".join(rows)

    def artifacts_markdown(self) -> str:
        blocks = []
        for artifact in self.artifacts.values():
            blocks.append(
                f"### {artifact.name} v{artifact.version}\n"
                f"Owner: {artifact.owner}\n\n{artifact.content}"
            )
        return "\n\n".join(blocks)

    def to_dict(self) -> Dict[str, object]:
        return {
            "context": self.context,
            "messages": [asdict(message) for message in self.messages],
            "artifacts": {name: asdict(value) for name, value in self.artifacts.items()},
        }


class Agent:
    def __init__(self, name: str, role: str) -> None:
        self.name = name
        self.role = role

    def tell(self, workspace: SharedWorkspace, receiver: str, kind: str, content: str) -> None:
        workspace.post(self.name, receiver, kind, content)

    def save(self, workspace: SharedWorkspace, artifact_name: str, content: str) -> None:
        workspace.save_artifact(artifact_name, self.name, content)

    def run(self, workspace: SharedWorkspace) -> None:
        raise NotImplementedError


def compact_lines(lines: Iterable[str]) -> str:
    return "\n".join(line.rstrip() for line in lines if line.strip())


def extract_keywords(text: str) -> List[str]:
    tokens = re.findall(r"[A-Za-z0-9_+-]+|[\u4e00-\u9fff]{2,}", text)
    seen = set()
    keywords = []
    for token in tokens:
        normalized = token.lower()
        if normalized not in seen:
            seen.add(normalized)
            keywords.append(token)
    return keywords[:10]


class RequirementAnalystAgent(Agent):
    def __init__(self) -> None:
        super().__init__("RequirementAnalystAgent", "需求分析智能体")

    def run(self, workspace: SharedWorkspace) -> None:
        objective = workspace.context["objective"]
        keywords = extract_keywords(objective)
        content = compact_lines(
            [
                "目标理解：",
                f"- 用户希望完成：{objective}",
                "- 产出需要同时满足演示性与可落地性：既有可运行代码，也有清晰项目说明。",
                "- 系统应体现多 agent 协作，而不是单个函数顺序执行。",
                "",
                "关键需求：",
                "- 任务拆解：将模糊目标转成角色化子任务。",
                "- 共享记忆：所有 agent 通过公共工作区交换消息与产物。",
                "- 质量闭环：评审 agent 对产物打分并推动修改。",
                "- 最终交付：生成适合项目申请或展示的中文材料。",
                "",
                f"识别关键词：{', '.join(keywords) if keywords else '多 agent, 协作, 代码, 申请'}",
            ]
        )
        self.save(workspace, "需求分析", content)
        self.tell(workspace, "CoordinatorAgent", "analysis_ready", "已完成需求分析，并提取出核心交付标准。")


class SolutionArchitectAgent(Agent):
    def __init__(self) -> None:
        super().__init__("SolutionArchitectAgent", "方案架构智能体")

    def run(self, workspace: SharedWorkspace) -> None:
        analysis = workspace.require_artifact("需求分析").content
        content = compact_lines(
            [
                "系统架构：",
                "- CoordinatorAgent：负责流程编排、回合推进和最终报告生成。",
                "- RequirementAnalystAgent：将用户目标拆成验收标准。",
                "- SolutionArchitectAgent：设计 agent 拓扑、共享状态和消息协议。",
                "- ImplementationAgent：根据架构生成执行方案与代码结构。",
                "- ReviewAgent：检查完整性、风险和可展示性，并给出修订意见。",
                "- ProposalWriterAgent：整合全部产物，生成项目申请文案。",
                "",
                "协作机制：",
                "- Message：记录 sender、receiver、kind、content、round_id。",
                "- Artifact：保存每个 agent 的阶段性产物，并自动版本化。",
                "- SharedWorkspace：作为黑板系统，提供消息总线和共享记忆。",
                "- Review Loop：评审低于阈值时，Coordinator 触发 ImplementationAgent 二次修订。",
                "",
                "来自需求分析的依据：",
                textwrap.indent(analysis, "  "),
            ]
        )
        self.save(workspace, "系统架构", content)
        self.tell(workspace, "ImplementationAgent", "architecture_ready", "架构已就绪，可以进入实现方案设计。")


class ImplementationAgent(Agent):
    def __init__(self) -> None:
        super().__init__("ImplementationAgent", "实现智能体")

    def run(self, workspace: SharedWorkspace) -> None:
        architecture = workspace.require_artifact("系统架构").content
        feedback_artifact = workspace.get_artifact("评审反馈")
        revision_note = ""
        if feedback_artifact:
            revision_note = compact_lines(
                [
                    "",
                    "根据评审反馈的修订：",
                    "- 增加输出报告结构，便于直接粘贴到项目申请材料。",
                    "- 强化可观测性：保留完整协作 transcript。",
                    "- 强化可扩展性：每个 agent 都是独立类，可替换为真实 LLM 调用。",
                    "- 明确质量门槛：评审分数达到 90 才进入最终写作。",
                ]
            )

        content = compact_lines(
            [
                "实现方案：",
                "- 使用 Python 标准库实现，避免申请演示时受依赖安装影响。",
                "- 每个 agent 继承同一个 Agent 基类，保持角色边界清晰。",
                "- CoordinatorAgent 按固定流程推进，也可扩展为 DAG/事件驱动调度。",
                "- SharedWorkspace 同时承担消息总线、共享记忆和产物仓库。",
                "- ReviewAgent 以规则检查模拟质量评审，真实环境可替换为人工/LLM 审查。",
                "",
                "核心流程：",
                "1. 用户输入目标。",
                "2. 需求分析 agent 产出验收标准。",
                "3. 架构 agent 设计协作拓扑。",
                "4. 实现 agent 生成落地方案。",
                "5. 评审 agent 检查质量并要求修订。",
                "6. 写作 agent 输出项目申请文案。",
                "",
                "可扩展方向：",
                "- 接入 OpenAI、Claude、本地模型等真实模型 provider。",
                "- 增加工具 agent，例如代码执行、网页检索、测试运行、UI 截图。",
                "- 将 SharedWorkspace 持久化到 SQLite/PostgreSQL。",
                "- 引入权限策略，控制 agent 可读写的上下文范围。",
                "",
                "架构输入摘要：",
                textwrap.indent(architecture[:1200], "  "),
                revision_note,
            ]
        )
        self.save(workspace, "实现方案", content)
        self.tell(workspace, "ReviewAgent", "implementation_ready", "实现方案已生成，请进行质量评审。")


class ReviewAgent(Agent):
    def __init__(self) -> None:
        super().__init__("ReviewAgent", "质量评审智能体")

    def run(self, workspace: SharedWorkspace) -> None:
        implementation = workspace.require_artifact("实现方案").content
        checks = {
            "角色分工": all(name in implementation for name in ["Agent", "Coordinator", "ReviewAgent"]),
            "共享记忆": "SharedWorkspace" in implementation,
            "消息记录": "transcript" in implementation.lower() or "消息" in implementation,
            "质量闭环": "评审" in implementation and ("修订" in implementation or "Review Loop" in implementation),
            "可扩展性": "扩展" in implementation or "provider" in implementation,
            "申请材料": "申请" in implementation or "项目" in implementation,
        }
        score = round(sum(1 for passed in checks.values() if passed) / len(checks) * 100)
        failed = [name for name, passed in checks.items() if not passed]
        feedback_lines = [
            f"评审分数：{score}/100",
            "检查结果：",
            *[f"- {name}: {'通过' if passed else '需要补充'}" for name, passed in checks.items()],
        ]
        if failed:
            feedback_lines.extend(
                [
                    "",
                    "修订建议：",
                    *[f"- 补充{name}相关说明。" for name in failed],
                ]
            )
        else:
            feedback_lines.extend(
                [
                    "",
                    "结论：方案具备清晰分工、共享记忆、质量闭环和申请展示价值，可以进入最终写作。",
                ]
            )

        feedback = compact_lines(feedback_lines)
        self.save(workspace, "评审反馈", feedback)
        self.tell(workspace, "CoordinatorAgent", "review_done", f"评审完成，当前分数 {score}/100。")


class ProposalWriterAgent(Agent):
    def __init__(self) -> None:
        super().__init__("ProposalWriterAgent", "申请文案智能体")

    def run(self, workspace: SharedWorkspace) -> None:
        objective = workspace.context["objective"]
        analysis = workspace.require_artifact("需求分析").content
        architecture = workspace.require_artifact("系统架构").content
        implementation = workspace.require_artifact("实现方案").content
        review = workspace.require_artifact("评审反馈").content
        content = compact_lines(
            [
                "# 项目申请说明：多 Agent 协作代码生成与评审系统",
                "",
                "## 一句话介绍",
                "这是一个可运行的多智能体协作原型：它把用户的模糊目标拆解为需求分析、架构设计、实现规划、质量评审和申请文案生成等多个角色任务，并通过共享工作区完成协作。",
                "",
                "## 申请目标",
                f"围绕“{objective}”，展示我能够设计并实现一个具备工程结构、协作机制和可解释输出的 AI agent 系统。",
                "",
                "## 核心亮点",
                "- 多角色协作：不同 agent 拥有明确职责，避免所有工作挤在一个提示词里。",
                "- 共享记忆机制：消息和产物都保存在 SharedWorkspace 中，可追踪、可复盘。",
                "- 质量闭环：ReviewAgent 会给出分数和修订建议，CoordinatorAgent 根据结果决定是否返工。",
                "- 低依赖可演示：仅使用 Python 标准库，便于在任意环境快速运行。",
                "- 可扩展架构：后续可以把规则 agent 替换为真实 LLM agent，接入代码执行、检索和部署工具。",
                "",
                "## 协作流程",
                "1. RequirementAnalystAgent 分析目标和验收标准。",
                "2. SolutionArchitectAgent 设计多 agent 拓扑与共享状态。",
                "3. ImplementationAgent 形成可落地实现方案。",
                "4. ReviewAgent 检查完整性、风险与展示价值。",
                "5. ProposalWriterAgent 生成最终申请材料。",
                "",
                "## 项目价值",
                "这个项目不是只生成一次性文本，而是把一个目标拆成多个专业角色持续协作：分析者负责理解，架构师负责结构，实现者负责落地，评审者负责质量，写作者负责表达。它体现了未来 AI 应用从“单轮问答”走向“可追踪、可协作、可迭代的工作流”的方向。",
                "",
                "## 已生成的内部产物摘要",
                "### 需求分析",
                textwrap.indent(analysis, "  "),
                "",
                "### 架构设计",
                textwrap.indent(architecture[:1600], "  "),
                "",
                "### 实现方案",
                textwrap.indent(implementation[:1600], "  "),
                "",
                "### 质量评审",
                textwrap.indent(review, "  "),
            ]
        )
        self.save(workspace, "项目申请文案", content)
        self.tell(workspace, "CoordinatorAgent", "proposal_ready", "最终项目申请文案已生成。")


class CoordinatorAgent(Agent):
    def __init__(self, quality_gate: int = 90, max_revision_rounds: int = 1) -> None:
        super().__init__("CoordinatorAgent", "协作编排智能体")
        self.quality_gate = quality_gate
        self.max_revision_rounds = max_revision_rounds
        self.analyst = RequirementAnalystAgent()
        self.architect = SolutionArchitectAgent()
        self.implementer = ImplementationAgent()
        self.reviewer = ReviewAgent()
        self.writer = ProposalWriterAgent()

    def run(self, workspace: SharedWorkspace) -> None:
        workspace.next_round()
        self.tell(workspace, "AllAgents", "kickoff", "开始多 agent 协作流程。")
        self.analyst.run(workspace)

        workspace.next_round()
        self.architect.run(workspace)

        workspace.next_round()
        self.implementer.run(workspace)
        self.reviewer.run(workspace)

        revisions = 0
        while self._review_score(workspace) < self.quality_gate and revisions < self.max_revision_rounds:
            revisions += 1
            workspace.next_round()
            self.tell(
                workspace,
                "ImplementationAgent",
                "revision_request",
                f"评审未达到 {self.quality_gate} 分，请根据反馈进行第 {revisions} 次修订。",
            )
            self.implementer.run(workspace)
            self.reviewer.run(workspace)

        workspace.next_round()
        self.writer.run(workspace)
        self.tell(workspace, "User", "done", "协作完成，已生成最终报告。")

    @staticmethod
    def _review_score(workspace: SharedWorkspace) -> int:
        feedback = workspace.require_artifact("评审反馈").content
        match = re.search(r"评审分数：(\d+)/100", feedback)
        return int(match.group(1)) if match else 0


def render_report(workspace: SharedWorkspace) -> str:
    proposal = workspace.require_artifact("项目申请文案").content
    return compact_lines(
        [
            "# 多 Agent 协作运行报告",
            "",
            "## 协作 Transcript",
            workspace.transcript_markdown(),
            "",
            "## 最终申请文案",
            proposal,
            "",
            "## 全量产物",
            workspace.artifacts_markdown(),
        ]
    )


def run_multi_agent_system(objective: str) -> SharedWorkspace:
    workspace = SharedWorkspace(objective=objective)
    CoordinatorAgent().run(workspace)
    return workspace


def main() -> None:
    parser = argparse.ArgumentParser(description="A runnable multi-agent collaboration demo for project applications.")
    parser.add_argument(
        "objective",
        nargs="*",
        help="The user goal to be processed by the multi-agent system.",
    )
    parser.add_argument("--save", type=Path, help="Optional path for saving the markdown report.")
    parser.add_argument("--json", action="store_true", help="Print structured JSON instead of markdown.")
    args = parser.parse_args()

    objective = " ".join(args.objective).strip() or "生成一个多 agent 协作的代码程序，并产出项目申请说明"
    workspace = run_multi_agent_system(objective)

    output = json.dumps(workspace.to_dict(), ensure_ascii=False, indent=2) if args.json else render_report(workspace)
    if args.save:
        args.save.write_text(output, encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
