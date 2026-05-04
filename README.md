# Multi-Agent Backend Assistant

一个**多智能体协同的后端学习与项目排错辅助系统**。

该项目通过多个 Agent 分工协作，完成需求拆解、知识讲解、代码辅助、Debug 排错、代码审查和复盘总结，适合用于后端学习、课程项目开发、MySQL / Redis 学习和项目报错排查。

## 项目亮点

- 多智能体协同流程，不是单轮问答
- 支持 `learn` 学习模式和 `debug` 排错模式
- 支持 MySQL、Redis、接口开发、日志排查、配置检查等场景
- 无需 API Key 也可以运行 mock 演示
- 配置 API Key 后可接入 OpenAI-compatible Chat Completions 接口
- 自动生成 Markdown 复盘报告
- 单文件实现，适合初学者阅读和二次开发

## Agent 分工

| Agent | 作用 |
| --- | --- |
| 需求分析 Agent | 拆解用户需求，明确目标、模块、步骤和风险点 |
| 知识讲解 Agent | 解释 MySQL、Redis、接口、事务、索引、缓存等知识点 |
| 代码辅助 Agent | 生成参考代码、伪代码、SQL 和 Redis 使用方案 |
| Debug Agent | 根据报错、日志、代码和配置给出排查路径 |
| 代码审查 Agent | 从健壮性、安全性、性能、日志和异常处理角度审查方案 |
| 复盘总结 Agent | 整合所有 Agent 输出，形成最终方案和学习笔记 |

## 运行环境

- Python 3.9+
- 默认不依赖第三方库

## 快速开始

```bash
python multi_agent_backend_assistant.py
```

如果没有配置 `LLM_API_KEY`，程序会自动使用 mock 模式，方便本地演示。

## 接入真实大模型

Linux / macOS：

```bash
export LLM_API_KEY="你的 API Key"
export LLM_API_URL="https://api.openai.com/v1/chat/completions"
export LLM_MODEL="gpt-4o-mini"
python multi_agent_backend_assistant.py
```

Windows PowerShell：

```powershell
$env:LLM_API_KEY="你的 API Key"
$env:LLM_API_URL="https://api.openai.com/v1/chat/completions"
$env:LLM_MODEL="gpt-4o-mini"
python multi_agent_backend_assistant.py
```

## 使用示例

### learn 模式

输入：

```text
我想实现一个用户登录接口，使用 MySQL 存用户，Redis 存验证码。
END
```

系统会依次运行：

```text
需求分析 Agent → 知识讲解 Agent → 代码辅助 Agent → 代码审查 Agent → 复盘总结 Agent
```

### debug 模式

输入：

```text
Spring Boot 项目连接 Redis 失败，报错 Connection refused。
END
```

然后继续补充报错、代码、配置和日志，系统会依次运行：

```text
需求分析 Agent → 知识讲解 Agent → Debug Agent → 代码审查 Agent → 复盘总结 Agent
```

## 输出结果

每次运行完成后，系统会：

1. 在控制台输出最终结果
2. 展示完整 Agent 协作过程
3. 自动生成一份 Markdown 报告，例如：

```text
multi_agent_report_20260505_153012.md
```

## GitHub 上传建议

```bash
git init
git add .
git commit -m "Initial commit: multi-agent backend assistant"
git branch -M main
git remote add origin https://github.com/你的用户名/multi-agent-backend-assistant.git
git push -u origin main
```

## 项目描述示例

> 我构建了一套多智能体协同的后端学习与项目排错辅助系统，用来解决初学后端时知识点零散、开发步骤不清晰、报错难定位的问题。系统通过需求分析 Agent、知识讲解 Agent、代码辅助 Agent、Debug Agent、代码审查 Agent 和复盘总结 Agent 分工协作，将学习和开发过程整理成“需求拆解—知识理解—方案生成—测试排错—代码审查—复盘沉淀”的闭环。

## 目录结构

```text
multi-agent-backend-assistant/
├── multi_agent_backend_assistant.py
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
└── LICENSE
```

## License

MIT
