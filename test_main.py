from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_check():
    """测试健康检查接口"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_jobs():
    """测试查询岗位列表接口"""
    response = client.get("/jobs")
    assert response.status_code == 200
    data = response.json()
    assert "jobs" in data
    assert isinstance(data["jobs"], list)


def test_match_resume_not_found():
    """测试传入不存在的 job_id 时，是否正确拦截并返回 404"""
    response = client.post(
        "/match-resume",
        json={"job_id": 99999, "resume_text": "测试简历内容"},
    )
    assert response.status_code == 404
    assert "不存在" in response.json()["detail"]