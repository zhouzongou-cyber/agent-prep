import json
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)

# 1. 定义本地工具函数（Agent 的“手脚”）
def search_repos(lang: str, min_stars: int = 0) -> list[dict]:
    with open("repos.json", "r", encoding="utf-8") as f:
        repos = json.load(f)
    return [
        r for r in repos
        if r.get("lang", "").lower() == lang.lower() and r.get("stars", 0) > min_stars
    ]

# 2. 给大模型看的“工具说明书”（JSON Schema 格式）
tools = [
    {
        "type": "function",
        "function": {
            "name": "search_repos",
            "description": "根据编程语言和最小 star 数，从本地仓库列表中筛选项目",
            "parameters": {
                "type": "object",
                "properties": {
                    "lang": {"type": "string", "description": "编程语言，如 Python、Java"},
                    "min_stars": {"type": "integer", "description": "最小 stars 数量"},
                },
                "required": ["lang"],
            },
        },
    }
]

# 3. 启动 Agent 对话流程
messages = [
    {"role": "user", "content": "帮我查一下本地仓库里，stars 大于 50 的 Python 项目有哪些？"}
]

# 第一次请求：让大模型决定要不要调工具
first_response = client.chat.completions.create(
    model="deepseek-chat",
    messages=messages,
    tools=tools,
)
msg = first_response.choices[0].message

# 判断大模型是否发出了“调用工具”的指令
if msg.tool_calls:
    messages.append(msg)  # 必须把大模型的调用指令原样存进对话历史

    for tool_call in msg.tool_calls:
        func_name = tool_call.function.name
        func_args = json.loads(tool_call.function.arguments)
        print(f"【Agent 决定调用工具】{func_name}，参数：{func_args}")

        if func_name == "search_repos":
            tool_result = search_repos(**func_args)
            print(f"【本地工具执行结果】{tool_result}")

            # 把工具执行结果以 role="tool" 塞回对话历史
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(tool_result, ensure_ascii=False),
                }
            )

    # 第二次请求：让大模型结合工具结果，生成最终给用户看的回答
    second_response = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        tools=tools,
    )
    print("\n【Agent 最终回答】\n" + second_response.choices[0].message.content)
else:
    print("大模型直接回答：", msg.content)