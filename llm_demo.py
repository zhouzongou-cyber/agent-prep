import os
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, ValidationError

# 1. 加载 .env 文件里的环境变量
load_dotenv()

# 2. 初始化 DeepSeek 客户端
client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)

# 3. 用 Pydantic 定义我们想要大模型返回的固定结构
class JobInfo(BaseModel):
    company: str
    role: str
    skills: list[str]

# 4. 准备一段测试用的招聘文案
jd_text = "苏州某AI初创公司急招后端+Agent实习生，要求熟悉Python、FastAPI、Git，会调大模型API和写RAG优先。"

try:
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {
                "role": "system",
                "content": '你是信息提取助手。请严格按 JSON 格式返回，包含字段：company(字符串), role(字符串), skills(字符串列表)。不要输出多余解释。',
            },
            {"role": "user", "content": jd_text},
        ],
        response_format={"type": "json_object"},  # 强制大模型输出合法 JSON
    )

    raw_json = response.choices[0].message.content
    print("大模型原始返回：", raw_json)

    # 5. 用 Pydantic 校验并解析成对象
    job = JobInfo.model_validate_json(raw_json)
    print("Pydantic 解析成功：", job)
    print("提取到的技能列表：", job.skills)

except ValidationError as e:
    print("大模型返回的字段不符合要求：", e)
except Exception as e:
    print("调用接口出错：", e)