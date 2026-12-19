import json
from pydantic import BaseModel, ValidationError

# 1. 定义数据模具（安检标准）
class Repo(BaseModel):
    name: str
    lang: str
    stars: int
    tags: list[str] = []  # 缺这个字段时自动默认空列表

# 2. 读取 repos.json
with open("repos.json", "r", encoding="utf-8") as f:
    raw_data = json.load(f)

# 3. 逐条过安检并筛选
picked: list[str] = []
for item in raw_data:
    try:
        # **item 的意思是把字典拆开，按字段名传进 Repo(...)
        repo = Repo(**item)
        if repo.lang == "Python" and repo.stars > 20 and "FastAPI" in repo.tags:
            picked.append(repo.name)
    except ValidationError as e:
        print(f"数据校验失败，已跳过：{item.get('name')} -> {e}")

print("Pydantic 筛选结果：", picked)