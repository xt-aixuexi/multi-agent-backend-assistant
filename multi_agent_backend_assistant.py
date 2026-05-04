"""
多智能体协同的后端学习与项目排错辅助系统

功能：
1. 多 Agent 分工协作：需求分析、知识讲解、代码辅助、Debug 排错、代码审查、复盘总结
2. 支持两种模式：
   - learn：后端知识学习与项目方案拆解
   - debug：根据报错、代码、配置、日志进行排错
3. 支持真实 LLM 调用，也支持无 API Key 时的本地 mock 演示模式
4. 单文件可运行，适合直接作为项目原型、GitHub 项目或表单描述依据

运行方式：
    python multi_agent_backend_assistant.py

可选环境变量：
    LLM_API_KEY      你的大模型 API Key
    LLM_API_URL      OpenAI-compatible Chat Completions 地址，例如：https://api.openai.com/v1/chat/completions
    LLM_MODEL        模型名称，例如：gpt-4o-mini

如果没有配置 LLM_API_KEY，程序会自动进入 mock 模式，便于本地演示流程。
"""

from __future__ import annotations

import json
import os
import textwrap
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


# =========================
# 基础数据结构
# =========================

@dataclass
class AgentMessage:
    role: str
    content: str
    agent_name: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


@dataclass
class AgentResult:
    agent_name: str
    task: str
    output: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowContext:
    mode: str
    user_input: str
    extra_info: Dict[str, str] = field(default_factory=dict)
    results: List[AgentResult] = field(default_factory=list)

    def add_result(self, result: AgentResult) -> None:
        self.results.append(result)

    def get_result_text(self, agent_name: str) -> str:
        for result in self.results:
            if result.agent_name == agent_name:
                return result.output
        return ""

    def all_previous_outputs(self) -> str:
        if not self.results:
            return "暂无上游 Agent 输出。"
        blocks = []
        for result in self.results:
            blocks.append(f"【{result.agent_name}】\n{result.output}")
        return "\n\n".join(blocks)


# =========================
# LLM 客户端
# =========================

class LLMClient:
    """OpenAI-compatible Chat Completions 客户端。

    为了方便演示，这里只使用 Python 标准库 urllib，不依赖第三方库。
    如果没有配置 API Key，会自动返回 mock 输出。
    """

    def __init__(self) -> None:
        self.api_key = os.getenv("LLM_API_KEY", "").strip()
        self.api_url = os.getenv("LLM_API_URL", "https://api.openai.com/v1/chat/completions").strip()
        self.model = os.getenv("LLM_MODEL", "gpt-4o-mini").strip()
        self.mock_mode = not bool(self.api_key)

    def chat(self, messages: List[AgentMessage], temperature: float = 0.2) -> str:
        if self.mock_mode:
            return self._mock_response(messages)

        payload = {
            "model": self.model,
            "messages": [
                {"role": msg.role, "content": msg.content}
                for msg in messages
            ],
            "temperature": temperature,
        }

        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self.api_url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                raw = response.read().decode("utf-8")
                result = json.loads(raw)
                return result["choices"][0]["message"]["content"].strip()
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="ignore")
            return f"LLM 调用失败：HTTP {e.code}\n{error_body}"
        except Exception as e:
            return f"LLM 调用失败：{type(e).__name__}: {e}"

    def _mock_response(self, messages: List[AgentMessage]) -> str:
        """没有 API Key 时的演示输出。"""
        last = messages[-1].content if messages else ""
        if "需求分析 Agent" in last:
            return """
1. 核心需求：将用户输入的后端功能或问题拆解成可执行步骤。
2. 涉及模块：接口设计、数据库表设计、Redis 缓存、异常处理、测试验证。
3. 建议流程：先明确输入输出，再设计表结构，然后实现接口逻辑，最后用日志和测试用例验证。
4. 风险点：需求边界不清、SQL 条件错误、缓存 key 不一致、异常没有被正确捕获。
""".strip()
        if "知识讲解 Agent" in last:
            return """
本问题涉及的核心知识包括：
1. MySQL：表结构设计、索引、事务、查询条件。
2. Redis：缓存 key 设计、过期时间、缓存穿透和缓存击穿。
3. 后端接口：请求参数校验、业务逻辑处理、异常返回。
建议先理解数据如何从接口进入，再看是否经过数据库或缓存，最后检查返回结果。
""".strip()
        if "代码辅助 Agent" in last:
            return """
参考实现思路：
1. Controller 层负责接收参数和返回结果。
2. Service 层负责业务逻辑，例如先查 Redis，未命中再查 MySQL。
3. DAO 层负责数据库查询。
4. 对关键步骤增加日志，方便 Debug Agent 后续分析。
示例伪代码：
- getUser(id)
- 先检查参数 id 是否为空
- 从 Redis 查询 user:{id}
- 如果未命中，查询 MySQL
- 查询成功后写入 Redis，并设置过期时间
""".strip()
        if "Debug Agent" in last:
            return """
排查路径：
1. 先看完整报错堆栈，定位是数据库、Redis、接口参数还是空指针问题。
2. 检查配置：MySQL 地址、端口、用户名、密码、Redis 连接地址是否正确。
3. 检查代码：参数是否为空，SQL 字段名是否正确，缓存 key 是否一致。
4. 检查数据：数据库中是否存在对应记录，Redis 中是否有旧缓存。
5. 修复后重新运行测试，并补充日志避免下次难以定位。
""".strip()
        if "代码审查 Agent" in last:
            return """
代码审查建议：
1. 参数入口需要做非空校验。
2. 数据库查询应避免拼接 SQL，优先使用参数化查询。
3. Redis key 命名需要统一，例如 user:{id}。
4. 异常需要统一返回，避免直接暴露系统错误。
5. 关键路径建议增加日志，例如缓存命中、数据库查询、异常捕获。
""".strip()
        if "复盘总结 Agent" in last:
            return """
本次流程形成了一个完整闭环：
1. 需求分析：先明确功能目标和输入输出。
2. 知识理解：梳理 MySQL、Redis、接口设计相关概念。
3. 代码实现：分层完成 Controller、Service、DAO 与缓存逻辑。
4. 排错验证：根据日志、配置、代码和数据逐步定位问题。
5. 复盘沉淀：记录问题原因、解决方案和易错点。
后续可以把常见问题整理成知识库，让 Debug Agent 优先参考历史经验。
""".strip()
        return "这是 mock 模式输出。配置 LLM_API_KEY 后可获得真实大模型回答。"


# =========================
# Agent 基类
# =========================

class BaseAgent:
    def __init__(self, name: str, role_prompt: str, llm: LLMClient) -> None:
        self.name = name
        self.role_prompt = role_prompt
        self.llm = llm

    def run(self, context: WorkflowContext) -> AgentResult:
        task_prompt = self.build_task_prompt(context)
        messages = [
            AgentMessage(role="system", content=self.role_prompt, agent_name=self.name),
            AgentMessage(role="user", content=task_prompt, agent_name=self.name),
        ]
        output = self.llm.chat(messages)
        return AgentResult(agent_name=self.name, task=task_prompt, output=output)

    def build_task_prompt(self, context: WorkflowContext) -> str:
        raise NotImplementedError


# =========================
# 具体 Agent
# =========================

class RequirementAgent(BaseAgent):
    def __init__(self, llm: LLMClient) -> None:
        super().__init__(
            name="需求分析 Agent",
            role_prompt=(
                "你是一个后端项目需求分析 Agent。"
                "你的任务是把用户的学习目标、功能需求或问题拆解成清晰的后端开发任务。"
                "请重点关注：核心目标、输入输出、涉及模块、开发步骤、风险点。"
            ),
            llm=llm,
        )

    def build_task_prompt(self, context: WorkflowContext) -> str:
        return f"""
请作为【需求分析 Agent】分析下面的用户输入。

模式：{context.mode}
用户输入：
{context.user_input}

请输出：
1. 用户真正想解决的核心问题
2. 涉及的后端模块
3. 推荐的处理步骤
4. 可能的风险点
""".strip()


class KnowledgeAgent(BaseAgent):
    def __init__(self, llm: LLMClient) -> None:
        super().__init__(
            name="知识讲解 Agent",
            role_prompt=(
                "你是一个后端知识讲解 Agent，擅长用通俗方式解释 MySQL、Redis、接口开发、事务、索引、缓存等知识。"
                "你的输出要适合初学者理解，同时要和当前任务强相关。"
            ),
            llm=llm,
        )

    def build_task_prompt(self, context: WorkflowContext) -> str:
        return f"""
请作为【知识讲解 Agent】，基于用户输入和上游分析，解释本任务涉及的关键知识点。

用户输入：
{context.user_input}

上游 Agent 输出：
{context.all_previous_outputs()}

请输出：
1. 涉及的 MySQL / Redis / 后端接口知识点
2. 每个知识点的通俗解释
3. 本任务中容易踩坑的地方
4. 给初学者的学习建议
""".strip()


class CodeAssistantAgent(BaseAgent):
    def __init__(self, llm: LLMClient) -> None:
        super().__init__(
            name="代码辅助 Agent",
            role_prompt=(
                "你是一个后端代码辅助 Agent。"
                "你负责根据需求生成参考代码、伪代码、SQL、Redis 使用示例或接口设计。"
                "代码要清晰、可解释，不要故意复杂化。"
            ),
            llm=llm,
        )

    def build_task_prompt(self, context: WorkflowContext) -> str:
        return f"""
请作为【代码辅助 Agent】，基于需求分析和知识讲解，给出实现方案。

用户输入：
{context.user_input}

上游 Agent 输出：
{context.all_previous_outputs()}

请输出：
1. 推荐的后端分层设计
2. 关键接口或函数设计
3. MySQL 表结构或 SQL 示例，若需要
4. Redis key 设计或缓存逻辑，若需要
5. 简洁的参考代码或伪代码
""".strip()


class DebugAgent(BaseAgent):
    def __init__(self, llm: LLMClient) -> None:
        super().__init__(
            name="Debug Agent",
            role_prompt=(
                "你是一个后端 Debug Agent。"
                "你负责根据报错、日志、代码、配置和上下文进行排错。"
                "请按优先级给出排查路径，不要只给结论。"
            ),
            llm=llm,
        )

    def build_task_prompt(self, context: WorkflowContext) -> str:
        extra = "\n".join([f"{k}:\n{v}" for k, v in context.extra_info.items()]) or "无"
        return f"""
请作为【Debug Agent】，分析下面的问题。

用户输入：
{context.user_input}

补充信息：
{extra}

上游 Agent 输出：
{context.all_previous_outputs()}

请输出：
1. 最可能的问题类型
2. 按优先级排序的可能原因
3. 每个原因的验证方法
4. 建议修改方案
5. 如何防止类似问题再次出现
""".strip()


class CodeReviewAgent(BaseAgent):
    def __init__(self, llm: LLMClient) -> None:
        super().__init__(
            name="代码审查 Agent",
            role_prompt=(
                "你是一个后端代码审查 Agent。"
                "你负责从健壮性、安全性、可维护性、性能、日志和异常处理角度进行审查。"
            ),
            llm=llm,
        )

    def build_task_prompt(self, context: WorkflowContext) -> str:
        return f"""
请作为【代码审查 Agent】，审查当前方案。

用户输入：
{context.user_input}

上游 Agent 输出：
{context.all_previous_outputs()}

请输出：
1. 当前方案中可能不稳的地方
2. 参数校验建议
3. MySQL / Redis 使用建议
4. 日志与异常处理建议
5. 可以改进的代码结构
""".strip()


class SummaryAgent(BaseAgent):
    def __init__(self, llm: LLMClient) -> None:
        super().__init__(
            name="复盘总结 Agent",
            role_prompt=(
                "你是一个复盘总结 Agent。"
                "你负责把多个 Agent 的输出整合成最终可执行方案和学习笔记。"
                "请输出清晰、结构化、适合沉淀到项目文档中。"
            ),
            llm=llm,
        )

    def build_task_prompt(self, context: WorkflowContext) -> str:
        return f"""
请作为【复盘总结 Agent】，整合全部 Agent 的输出，生成最终结果。

用户输入：
{context.user_input}

全部 Agent 输出：
{context.all_previous_outputs()}

请输出：
1. 最终结论
2. 完整处理流程
3. 推荐实现方案或排错方案
4. 本次涉及的后端知识点
5. 复盘笔记
6. 后续可以如何优化这个多 Agent 系统
""".strip()


# =========================
# 工作流编排器
# =========================

class MultiAgentOrchestrator:
    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm
        self.requirement_agent = RequirementAgent(llm)
        self.knowledge_agent = KnowledgeAgent(llm)
        self.code_agent = CodeAssistantAgent(llm)
        self.debug_agent = DebugAgent(llm)
        self.review_agent = CodeReviewAgent(llm)
        self.summary_agent = SummaryAgent(llm)

    def run(self, context: WorkflowContext) -> WorkflowContext:
        """根据不同模式运行不同 Agent 流程。"""
        print("\n🚀 启动多智能体协同流程...\n")

        if context.mode == "learn":
            pipeline = [
                self.requirement_agent,
                self.knowledge_agent,
                self.code_agent,
                self.review_agent,
                self.summary_agent,
            ]
        elif context.mode == "debug":
            pipeline = [
                self.requirement_agent,
                self.knowledge_agent,
                self.debug_agent,
                self.review_agent,
                self.summary_agent,
            ]
        else:
            raise ValueError("mode 只支持 learn 或 debug")

        for agent in pipeline:
            print(f"▶ 正在运行：{agent.name}")
            result = agent.run(context)
            context.add_result(result)
            print(f"✓ 完成：{agent.name}\n")

        return context


# =========================
# CLI 交互
# =========================

def print_banner() -> None:
    banner = """
============================================================
 多智能体协同：后端学习与项目排错辅助系统
============================================================
 模式说明：
 1. learn：用于学习知识、拆解功能、生成实现方案
 2. debug：用于分析报错、日志、代码和配置问题

 示例 learn：
  我想实现一个用户登录接口，使用 MySQL 存用户，Redis 存验证码。

 示例 debug：
  Spring Boot 项目连接 Redis 失败，报错 Connection refused。
============================================================
"""
    print(textwrap.dedent(banner))


def read_multiline_input(title: str) -> str:
    print(f"\n请输入{title}。输入 END 单独一行结束：")
    lines = []
    while True:
        line = input()
        if line.strip().upper() == "END":
            break
        lines.append(line)
    return "\n".join(lines).strip()


def collect_user_context(mode: str) -> WorkflowContext:
    user_input = read_multiline_input("你的需求或问题")
    extra_info: Dict[str, str] = {}

    if mode == "debug":
        print("\n你可以继续补充报错、代码、配置和日志。没有可以直接输入 END。")
        error_info = read_multiline_input("报错信息")
        code_info = read_multiline_input("相关代码")
        config_info = read_multiline_input("相关配置")
        log_info = read_multiline_input("日志信息")

        if error_info:
            extra_info["报错信息"] = error_info
        if code_info:
            extra_info["相关代码"] = code_info
        if config_info:
            extra_info["相关配置"] = config_info
        if log_info:
            extra_info["日志信息"] = log_info

    return WorkflowContext(mode=mode, user_input=user_input, extra_info=extra_info)


def save_report(context: WorkflowContext, filename: Optional[str] = None) -> str:
    if filename is None:
        filename = f"multi_agent_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"

    lines = [
        "# 多智能体协同报告",
        "",
        f"- 模式：{context.mode}",
        f"- 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## 用户输入",
        "",
        context.user_input,
        "",
    ]

    if context.extra_info:
        lines.append("## 补充信息")
        lines.append("")
        for key, value in context.extra_info.items():
            lines.append(f"### {key}")
            lines.append("")
            lines.append("```text")
            lines.append(value)
            lines.append("```")
            lines.append("")

    lines.append("## Agent 输出")
    lines.append("")
    for result in context.results:
        lines.append(f"### {result.agent_name}")
        lines.append("")
        lines.append(result.output)
        lines.append("")

    with open(filename, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return filename


def print_final_report(context: WorkflowContext) -> None:
    print("\n" + "=" * 60)
    print("最终结果")
    print("=" * 60)

    final_output = context.results[-1].output if context.results else "没有生成结果。"
    print(final_output)

    print("\n" + "=" * 60)
    print("完整 Agent 过程")
    print("=" * 60)
    for result in context.results:
        print(f"\n## {result.agent_name}\n")
        print(result.output)


def main() -> None:
    print_banner()

    llm = LLMClient()
    if llm.mock_mode:
        print("当前未检测到 LLM_API_KEY，系统将使用 mock 模式演示流程。")
    else:
        print(f"当前使用模型：{llm.model}")

    while True:
        mode = input("\n请选择模式 learn/debug，或输入 q 退出：").strip().lower()
        if mode in {"q", "quit", "exit"}:
            print("已退出。")
            return
        if mode not in {"learn", "debug"}:
            print("请输入 learn 或 debug。")
            continue

        context = collect_user_context(mode)
        if not context.user_input:
            print("用户输入不能为空。")
            continue

        orchestrator = MultiAgentOrchestrator(llm)
        context = orchestrator.run(context)
        print_final_report(context)

        filename = save_report(context)
        print(f"\n报告已保存：{filename}")

        again = input("\n是否继续运行？y/n：").strip().lower()
        if again != "y":
            print("已退出。")
            break


if __name__ == "__main__":
    main()
