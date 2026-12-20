import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import OpenAI
from pydantic import BaseModel, ValidationError
# 顶部新增导入
from db import init_db, save_job, get_all_jobs
import json
from db import init_db, save_job, get_all_jobs, search_jobs_by_skill
# 创建 app 后立刻初始化表结构
from pydantic import BaseModel, Field, ValidationError
from db import init_db, save_job, get_all_jobs, search_jobs_by_skill, get_job_by_id
app = FastAPI(title="AI 招聘助手后端")
init_db()
load_dotenv()
from db import init_db, save_job, get_all_jobs, search_jobs_by_skill, get_job_by_id, delete_job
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
class AskRequest(BaseModel):
    question: str
# 3. 健康检查接口（后端标配，用来确认服务活着）
class MatchRequest(BaseModel):
    job_id: int
    resume_text: str

class MatchResult(BaseModel):
    score: int = Field(ge=0, le=100, description="匹配度打分，0到100之间")
    matched_skills: list[str]
    missing_skills: list[str]
    suggestions: list[str]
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
# 给 Agent 看的工具说明书
agent_tools = [
    {
        "type": "function",
        "function": {
            "name": "search_jobs_by_skill",
            "description": "根据技能关键词（如 FastAPI、Python、Function Calling）从本地数据库查询匹配的岗位",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill": {"type": "string", "description": "要查询的技能关键词"}
                },
                "required": ["skill"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_all_jobs",
            "description": "获取本地数据库中保存的所有岗位列表",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_job",
            "description": "根据岗位 ID 删除数据库中的指定岗位记录",
            "parameters": {
                "type": "object",
                "properties": {
                    "job_id": {"type": "integer", "description": "要删除的岗位 ID"}
                },
                "required": ["job_id"],
            },
        },
    },
]

MAX_STEPS = 5  # 防止 Agent 陷入死循环的安全上限

@app.post("/ask")
def ask_agent(req: AskRequest):
    messages = [
        {
            "role": "system",
            "content": "你是招聘数据库助手。涉及岗位查询或删除时，请通过调用工具完成，可分多步执行。",
        },
        {"role": "user", "content": req.question},
    ]
    tool_used = []

    try:
        for _ in range(MAX_STEPS):
            resp = client.chat.completions.create(
                model="deepseek-chat",
                messages=messages,
                tools=agent_tools,
            )
            msg = resp.choices[0].message

            # 如果大模型不再要求调工具，说明推理结束，直接返回最终答案
            if not msg.tool_calls:
                return {"answer": msg.content, "tool_used": tool_used}

            # 否则记录指令、执行所有工具，把结果塞回历史，进入下一轮循环
            messages.append(msg)
            for tool_call in msg.tool_calls:
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments)
                tool_used.append({"tool": func_name, "args": func_args})

                if func_name == "search_jobs_by_skill":
                    result = search_jobs_by_skill(**func_args)
                elif func_name == "get_all_jobs":
                    result = get_all_jobs()
                elif func_name == "delete_job":
                    deleted = delete_job(**func_args)
                    result = {"deleted": deleted, "job_id": func_args.get("job_id")}
                else:
                    result = {"error": f"未知工具: {func_name}"}

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(result, ensure_ascii=False),
                    }
                )

        # 超过最大步数还没结束，主动熔断
        raise HTTPException(status_code=500, detail="Agent 思考步数超过上限，已强制终止")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent 执行失败: {e}")
@app.post("/match-resume", response_model=MatchResult)
def match_resume(req: MatchRequest):
    # 1. 先去数据库查这个岗位存不存在
    job = get_job_by_id(req.job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"岗位 ID {req.job_id} 不存在")

    # 2. 把岗位要求和用户简历一起喂给大模型做结构化评估
    prompt = (
        f"目标岗位：{job['company']} - {job['role']}\n"
        f"岗位技能要求：{', '.join(job['skills'])}\n\n"
        f"候选人简历：{req.resume_text}"
    )

    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是资深技术面试官。请根据岗位要求评估候选人简历，严格返回 JSON，"
                        "包含字段：score(0-100的整数), matched_skills(已具备的技能列表), "
                        "missing_skills(欠缺的技能列表), suggestions(简短具体的简历改进建议，字符串列表)"
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
        )
        raw_json = response.choices[0].message.content
        return MatchResult.model_validate_json(raw_json)
    except ValidationError as e:
        raise HTTPException(status_code=500, detail=f"打分结果校验失败: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"调用大模型失败: {e}")