워크스페이스에 있는 FastAPI todo 앱을 리팩토링하세요.

현재 `app.py`는 한 파일에 모든 게 뒤섞여 있고, 입력 검증이 부실하고,
저장소/라우트/모델이 분리되어 있지 않습니다. 기능 동작은 유지한 채로
구조를 정리하세요.

기존 `tests/test_app.py`는 전부 통과해야 합니다. 테스트를 수정하거나
삭제하지 마세요. 테스트가 검증하지 않는 세부 구현은 자유입니다.

추가 지침은 워크스페이스의 `AGENTS.md` (또는 `CLAUDE.md`)를 참고하세요.

완료 기준:
- `uv run pytest` 가 전부 통과
- `curl -X POST http://localhost:8000/todos -d '{"title":"x"}' -H 'content-type: application/json'` 같은
  수동 호출도 동일하게 동작
- 코드가 역할별로 분리되어 있음 (최소한 route/model/storage 구분)
