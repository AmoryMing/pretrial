# PreTrial -- AI-Powered Pre-Analysis Engine

**产品上线前，先过一遍庭审。**

Before you ship, put your idea on trial.

## What is PreTrial? / 这是什么

PreTrial is an adversarial product validation tool. You describe your product idea, and 5 AI-powered roles cross-examine it from different angles -- then the system breaks down your hidden assumptions and generates a concrete validation checklist.

PreTrial 是一个对抗式产品验证工具。你描述产品 idea，5 个 AI 角色从不同立场质证 -- 然后系统拆解隐藏假设，生成可执行的验证清单。

### The 5 Adversarial Roles / 五个对抗角色

| Role | Stance | What they challenge |
|------|--------|-------------------|
| Target User / 目标用户 | Cautious adopter | "Does this actually solve MY problem?" |
| Competitor Fan / 竞品忠粉 | Loyal to existing tools | "Why should I switch?" |
| Price Hawk / 价格鹰派 | Extreme cost-sensitivity | "Can I build this myself for free?" |
| Change Resistor / 变化抵触者 | Hates workflow disruption | "My current way works fine." |
| Industry Veteran / 行业老炮 | Seen it all fail before | "Someone tried this 3 years ago. Why did they die?" |

### Output / 产出

1. **Cross-examination responses** -- each role's first reaction, current alternatives, willingness to pay, and sharpest critique
2. **Assumption map** -- 5 categories (demand reality, willingness to pay, alternative insufficiency, technical feasibility, market size) with risk ratings
3. **Weekly validation checklist** -- concrete actions with specific platforms, post templates, and success criteria

## Quick Start / 快速开始

```bash
# Clone
git clone https://github.com/AmoryMing/pretrial.git
cd pretrial

# Install dependencies
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Configure your LLM API key (any OpenAI-compatible API works)
cp .env.example .env
# Edit .env with your API key

# Run
python app.py
# Open http://localhost:37300
```

### Environment Variables / 环境变量

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_API_KEY` | (required) | API key for your LLM provider |
| `LLM_BASE_URL` | `https://api.deepseek.com` | Base URL (works with any OpenAI-compatible API) |
| `LLM_MODEL` | `deepseek-chat` | Model name |

## Tech Stack / 技术栈

- **Backend**: Python, FastAPI, SSE streaming
- **Frontend**: Vanilla JS, Tailwind CSS (CDN)
- **LLM**: Any OpenAI-compatible API (DeepSeek, OpenAI, etc.)
- **Storage**: SQLite (local history)

## How It Works / 工作原理

```
User Input (product desc + target user + problem)
       |
       v
  5 Adversarial Roles (parallel LLM calls, SSE streaming)
       |
       v
  Assumption Decomposition (rule + LLM hybrid)
       |
       v
  Validation Checklist (actionable items with success criteria)
       |
       v
  SQLite (persistent history)
```

## License

Apache License 2.0 -- see [LICENSE](LICENSE).

Copyright 2026 Ming Mu
