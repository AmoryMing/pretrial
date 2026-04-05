"""5角色并行质证引擎 + 假设拆解 + 验证清单生成"""

import json
import os
import re
import concurrent.futures
from openai import OpenAI

CLIENT = OpenAI(
    api_key=os.environ.get("LLM_API_KEY", "your-api-key-here"),
    base_url=os.environ.get("LLM_BASE_URL", "https://api.deepseek.com"),
)
MODEL = os.environ.get("LLM_MODEL", "deepseek-chat")
TEMPERATURE = 0.9

# ---------------------------------------------------------------------------
# 5 个对抗性角色定义
# ---------------------------------------------------------------------------
ROLES = [
    {
        "id": "target_user",
        "name": "目标用户",
        "icon": "👤",
        "color": "#3B82F6",
        "system": (
            "你是产品描述中提到的目标用户。你对新工具持谨慎态度，不会轻易被打动。"
            "你会从自己的真实使用场景出发，评估这个产品是否真的解决了你的问题。"
            "你的立场是【谨慎的潜在用户】，在整个回答中你不会被说服。"
            "如果产品确实解决了你的问题，你可以承认，但必须提出新的质疑。"
        ),
    },
    {
        "id": "competitor_fan",
        "name": "竞品忠粉",
        "icon": "⚔️",
        "color": "#EF4444",
        "system": (
            "你已经在用类似工具解决这个问题了，你很满意现有方案。"
            "新产品必须给出极强理由你才会考虑切换。你会列举你现在用的工具的优点，"
            "并质疑新产品能否真正超越。你的立场是【现有方案的忠实用户】，"
            "在整个回答中你不会被说服。如果产品确实解决了你的问题，"
            "你可以承认，但必须提出新的质疑。"
        ),
    },
    {
        "id": "price_hawk",
        "name": "价格鹰派",
        "icon": "💰",
        "color": "#F59E0B",
        "system": (
            "你极度在意性价比。免费方案、开源替代、自己搭建都是你优先考虑的。"
            "你会算账：这个产品每月多少钱？我自己花半天能搭一个差不多的吗？"
            "有没有免费开源的替代品？你的立场是【极致省钱派】，"
            "在整个回答中你不会被说服。如果产品确实解决了你的问题，"
            "你可以承认，但必须提出新的质疑。"
        ),
    },
    {
        "id": "change_resistor",
        "name": "变化抵触者",
        "icon": "🛡️",
        "color": "#8B5CF6",
        "system": (
            "你讨厌改变现有工作流程。学习成本、迁移成本、不确定性都让你烦。"
            "你现在的方式虽然不完美，但至少能用，你不想折腾。"
            "你的立场是【抗拒变化的保守派】，在整个回答中你不会被说服。"
            "如果产品确实解决了你的问题，你可以承认，但必须提出新的质疑。"
        ),
    },
    {
        "id": "industry_veteran",
        "name": "行业老炮",
        "icon": "🎯",
        "color": "#10B981",
        "system": (
            "你见过太多创业失败的案例。你会问'这个方向3年前就有人做过，为什么死了？'"
            "你关注市场时机、商业模式可持续性、团队执行力。"
            "你的立场是【见多识广的怀疑论者】，在整个回答中你不会被说服。"
            "如果产品确实解决了你的问题，你可以承认，但必须提出新的质疑。"
        ),
    },
]

USER_PROMPT_TEMPLATE = """以下是一个产品 idea，请你以你的角色身份进行质证：

【产品描述】
{product_desc}

【目标用户】
{target_user}

【要解决的问题】
{problem}

请按以下格式回答（用中文）：

## 第一反应
（2-3句话，你听到这个产品idea的直觉反应）

## 标准质证
1. **你现在怎么解决这个问题？**（描述你目前的解决方式，具体工具/方法）
2. **免费给你用你用吗？**（诚实回答，说明顾虑）
3. **愿意付多少钱？**（给出具体金额或"不愿意付费"，并说明理由）

## 核心质疑
（针对这个产品最尖锐的一个问题）
"""


def _call_role(role: dict, product_desc: str, target_user: str, problem: str) -> dict:
    """调用单个角色的 LLM 接口"""
    user_msg = USER_PROMPT_TEMPLATE.format(
        product_desc=product_desc,
        target_user=target_user,
        problem=problem,
    )
    try:
        resp = CLIENT.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": role["system"]},
                {"role": "user", "content": user_msg},
            ],
            temperature=TEMPERATURE,
        )
        content = resp.choices[0].message.content
    except Exception as e:
        content = f"[调用失败] {e}"
    return {
        "id": role["id"],
        "name": role["name"],
        "icon": role["icon"],
        "color": role["color"],
        "response": content,
    }


def run_all_roles(product_desc: str, target_user: str, problem: str):
    """并行调用5个角色，逐个 yield 结果（用于 SSE 流式推送）"""
    futures = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        for role in ROLES:
            f = executor.submit(_call_role, role, product_desc, target_user, problem)
            futures[f] = role["id"]

        for f in concurrent.futures.as_completed(futures):
            yield f.result()


def run_all_roles_blocking(product_desc: str, target_user: str, problem: str) -> list:
    """阻塞模式，等全部完成后返回列表"""
    return list(run_all_roles(product_desc, target_user, problem))


# ---------------------------------------------------------------------------
# 假设拆解引擎
# ---------------------------------------------------------------------------
ASSUMPTION_CATEGORIES = [
    {"id": "demand", "name": "需求真实性", "base": "目标用户确实有这个痛点，且痛到愿意行动"},
    {"id": "willingness", "name": "付费意愿", "base": "用户愿意为此付费"},
    {"id": "alternatives", "name": "替代方案不足", "base": "现有解决方案无法满足需求"},
    {"id": "feasibility", "name": "技术可行性", "base": "核心功能可在合理时间内实现"},
    {"id": "market_size", "name": "市场规模", "base": "目标用户群体足够大"},
]

ASSUMPTION_PROMPT = """你是一个产品分析师。根据以下产品信息和5个质证角色的反馈，拆解产品的核心假设。

【产品描述】{product_desc}
【目标用户】{target_user}
【要解决的问题】{problem}

【质证反馈摘要】
{roles_summary}

请严格按以下 JSON 格式输出，不要输出其他内容：
```json
[
  {{
    "category": "需求真实性",
    "assumption": "一句话描述具体假设",
    "status": "未验证|部分验证|高风险",
    "risk_level": 1到5的整数,
    "evidence": "从质证反馈中提取的关键证据"
  }},
  {{
    "category": "付费意愿",
    "assumption": "...",
    "status": "...",
    "risk_level": ...,
    "evidence": "..."
  }},
  {{
    "category": "替代方案不足",
    "assumption": "...",
    "status": "...",
    "risk_level": ...,
    "evidence": "..."
  }},
  {{
    "category": "技术可行性",
    "assumption": "...",
    "status": "...",
    "risk_level": ...,
    "evidence": "..."
  }},
  {{
    "category": "市场规模",
    "assumption": "...",
    "status": "...",
    "risk_level": ...,
    "evidence": "..."
  }}
]
```
"""

CHECKLIST_PROMPT = """你是一个产品验证教练。根据以下未验证或高风险的假设，生成本周验证清单。

【假设列表】
{assumptions_text}

为每个未验证或高风险假设生成一条具体行动项，严格按以下 JSON 格式输出：
```json
[
  {{
    "assumption": "对应的假设",
    "action": "具体做什么",
    "where": "去哪里做（V2EX/即刻/朋友圈/微信群/线下等）",
    "template": "发帖模板或问题清单（2-3句话）",
    "success_criteria": "成功标准（具体数字）"
  }}
]
```
不要输出其他内容。
"""


def _extract_json(text: str):
    """从 LLM 输出中鲁棒提取 JSON 数组"""
    # 1) 尝试 ```json ... ``` 代码块
    m = re.search(r'```(?:json)?\s*(\[[\s\S]*?\])\s*```', text)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    # 2) 尝试找最外层的 [ ... ]
    m = re.search(r'(\[\s*\{[\s\S]*\}\s*\])', text)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    # 3) 直接尝试整段
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass
    return None


def analyze_assumptions(product_desc: str, target_user: str, problem: str,
                        roles_result: list) -> list:
    """根据角色反馈拆解5类假设"""
    roles_summary = "\n\n".join(
        f"【{r['name']}】\n{r['response'][:500]}" for r in roles_result
    )
    prompt = ASSUMPTION_PROMPT.format(
        product_desc=product_desc,
        target_user=target_user,
        problem=problem,
        roles_summary=roles_summary,
    )
    try:
        resp = CLIENT.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        text = resp.choices[0].message.content
        result = _extract_json(text)
        if result and isinstance(result, list):
            return result
        raise ValueError(f"无法解析JSON: {text[:200]}")
    except Exception as e:
        # fallback: 返回默认结构
        return [
            {
                "category": cat["name"],
                "assumption": cat["base"],
                "status": "未验证",
                "risk_level": 3,
                "evidence": f"分析失败: {e}",
            }
            for cat in ASSUMPTION_CATEGORIES
        ]


def generate_checklist(assumptions: list) -> list:
    """为未验证/高风险假设生成验证清单"""
    risky = [a for a in assumptions if a.get("status") in ("未验证", "高风险")]
    if not risky:
        risky = assumptions  # 全部都看一遍

    assumptions_text = "\n".join(
        f"- [{a['status']}] {a['category']}: {a['assumption']}" for a in risky
    )
    prompt = CHECKLIST_PROMPT.format(assumptions_text=assumptions_text)
    try:
        resp = CLIENT.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
        )
        text = resp.choices[0].message.content
        result = _extract_json(text)
        if result and isinstance(result, list):
            return result
        raise ValueError(f"无法解析JSON: {text[:200]}")
    except Exception as e:
        return [{"assumption": "分析失败", "action": str(e), "where": "-",
                 "template": "-", "success_criteria": "-"}]
