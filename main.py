import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import OpenAI
from pydantic import BaseModel, ValidationError
# 顶部新增导入
from db import init_db, save_job, get_all_jobs

# 创建 app 后立刻初始化表结构
app = FastAPI(title="AI 招聘助手后端")
init_db()
load_dotenv()

# 1. 创建 FastAPI 应用实例
app = FastAPI(title="AI 招聘助手后端")

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)

# 2. 定义接口的“输入”和“输出”模具
class JDRequest(BaseModel):
    text: str  # 前端必须传一个名为 text 的字符串

class JobInfo(BaseModel):
    company: str
    role: str
    skills: list[str]

# 3. 健康检查接口（后端标配，用来确认服务活着）
@app.get("/health")
def health_check():
    return {"status": "ok"}

# 4. 核心业务接口：接收 JD 文案，返回结构化信息
@app.post("/extract-jd", response_model=JobInfo)
def extract_jd(req: JDRequest):
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {
                    "role": "system",
                    "content": "你是信息提取助手。请严格按 JSON 格式返回，包含字段：company(字符串), role(字符串), skills(字符串列表)。不要输出多余解释。",
                },
                {"role": "user", "content": req.text},
            ],
            response_format={"type": "json_object"},
        )
# 修改 extract_jd 里的这两行：
        raw_json = response.choices[0].message.content
        job = JobInfo.model_validate_json(raw_json)
        save_job(job.company, job.role, job.skills)
        return job
    except ValidationError as e:
        raise HTTPException(status_code=500, detail=f"大模型返回格式校验失败: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"调用大模型接口失败: {e}")
# 文件末尾新增查询接口：
@app.get("/jobs")
def list_jobs():
    return {"jobs": get_all_jobs()}