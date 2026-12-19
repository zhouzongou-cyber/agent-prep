import json
def load_json_file(file_path: str) -> list[dict]:
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"错误：找不到文件 {file_path}")
        return []
    except json.JSONDecodeError:
        print(f"错误：{file_path} 不是合法的 JSON 格式")
        return []

def filter_repos(repos: list[dict], target_lang: str, min_stars: int = 20) -> list[str]:
    picked: list[str] = []
    for repo in repos:
        if repo.get("lang") == target_lang and repo.get("stars", 0) > min_stars and "FastAPI" in repo.get("tags", []):
            picked.append(repo["name"])
    return picked

# 1. 调用读取函数
repos = load_json_file("repos.json")

# 2. 调用筛选函数
picked = filter_repos(repos, "Python", 20)

# 3. 把结果写进 picked.json
with open("picked.json", "w", encoding="utf-8") as f:
    json.dump(picked, f, ensure_ascii=False, indent=2)

print("筛选完成：", picked)