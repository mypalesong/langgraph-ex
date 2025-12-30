---
sidebar_position: 7
---

# 12. Error Handling (오류 처리)

그래프 실행 중 발생하는 오류를 처리하는 패턴입니다.

## 학습 목표

- 노드 내 예외 처리
- 오류 복구 전략
- 재시도 로직 구현
- 폴백(Fallback) 패턴
- Circuit Breaker 패턴

## 오류 처리 전략

| 전략 | 설명 | 사용 시점 |
|------|------|----------|
| Fallback | 실패 시 대체 값 사용 | 기본값이 있는 경우 |
| Retry | 일시적 오류에 재시도 | 네트워크, API 오류 |
| Circuit Breaker | 연속 실패 시 차단 | 외부 서비스 보호 |

## 1. Fallback 패턴

오류 발생 시 대체 경로로 분기합니다.

```python
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END


class ErrorState(TypedDict):
    input: str
    error_message: str
    result: str


def risky_operation(state: ErrorState) -> ErrorState:
    """오류를 상태에 기록하는 안전한 방식"""
    try:
        # 실패할 수 있는 작업
        if some_condition:
            raise ValueError("작업 실패")
        return {"result": "성공", "error_message": ""}
    except Exception as e:
        return {"error_message": str(e)}


def check_error(state: ErrorState) -> Literal["success", "error"]:
    if state.get("error_message"):
        return "error"
    return "success"


def handle_error(state: ErrorState) -> ErrorState:
    """폴백 처리"""
    return {"result": f"[폴백] 기본값 사용"}


def create_fallback_graph():
    graph = StateGraph(ErrorState)

    graph.add_node("operation", risky_operation)
    graph.add_node("error_handler", handle_error)
    graph.add_node("finalize", lambda s: s)

    graph.add_edge(START, "operation")
    graph.add_conditional_edges(
        "operation",
        check_error,
        {"success": "finalize", "error": "error_handler"}
    )
    graph.add_edge("error_handler", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile()
```

## 2. Retry 패턴

실패 시 재시도합니다.

```python
class RetryState(TypedDict):
    input: str
    attempt: int
    max_attempts: int
    success: bool
    result: str


def attempt_operation(state: RetryState) -> RetryState:
    """재시도 가능한 작업"""
    attempt = state["attempt"] + 1

    # 시도할수록 성공 확률 증가 (시뮬레이션)
    import random
    if random.random() < 0.3 + (attempt * 0.2):
        return {
            "attempt": attempt,
            "success": True,
            "result": f"성공! (시도 {attempt}회)",
        }
    return {"attempt": attempt, "success": False}


def should_retry(state: RetryState) -> Literal["retry", "success", "give_up"]:
    if state["success"]:
        return "success"
    if state["attempt"] < state["max_attempts"]:
        return "retry"
    return "give_up"


def create_retry_graph():
    graph = StateGraph(RetryState)

    graph.add_node("attempt", attempt_operation)
    graph.add_node("success", lambda s: {"result": "완료"})
    graph.add_node("give_up", lambda s: {"result": "최대 재시도 초과"})

    graph.add_edge(START, "attempt")
    graph.add_conditional_edges(
        "attempt",
        should_retry,
        {
            "retry": "attempt",  # 자기 자신으로 루프
            "success": "success",
            "give_up": "give_up",
        }
    )
    graph.add_edge("success", END)
    graph.add_edge("give_up", END)

    return graph.compile()
```

### 재시도 그래프 구조

```mermaid
graph TD
    START --> attempt
    attempt -->|성공| success
    attempt -->|재시도| attempt
    attempt -->|포기| give_up
    success --> END
    give_up --> END
```

## 3. Circuit Breaker 패턴

연속 실패가 임계값을 넘으면 빠르게 실패합니다.

```python
class CircuitState(TypedDict):
    input: str
    failures: int
    failure_threshold: int
    circuit_open: bool
    result: str


def check_circuit(state: CircuitState) -> Literal["open", "closed"]:
    """회로 상태 확인"""
    if state["circuit_open"] or state["failures"] >= state["failure_threshold"]:
        return "open"
    return "closed"


def normal_operation(state: CircuitState) -> CircuitState:
    """정상 작업 (회로 닫힘)"""
    import random
    if random.random() < 0.5:
        return {"failures": state["failures"] + 1, "result": ""}
    return {"failures": 0, "result": "성공"}  # 성공 시 리셋


def circuit_fallback(state: CircuitState) -> CircuitState:
    """회로 열림 시 폴백"""
    return {
        "circuit_open": True,
        "result": "[Circuit Open] 폴백 응답",
    }


def create_circuit_breaker():
    graph = StateGraph(CircuitState)

    graph.add_node("normal", normal_operation)
    graph.add_node("fallback", circuit_fallback)

    graph.add_conditional_edges(
        START,
        check_circuit,
        {"closed": "normal", "open": "fallback"}
    )
    graph.add_edge("normal", END)
    graph.add_edge("fallback", END)

    return graph.compile()
```

## 오류 처리 모범 사례

### 1. 예외를 상태로 변환

```python
def safe_node(state):
    try:
        result = risky_operation()
        return {"result": result, "error": None}
    except Exception as e:
        return {"result": None, "error": str(e)}
```

### 2. 로깅 추가

```python
import logging

def node_with_logging(state):
    try:
        return do_work(state)
    except Exception as e:
        logging.error(f"Node failed: {e}")
        return {"error": str(e)}
```

### 3. 지수 백오프 재시도

```python
import time

def retry_with_backoff(func, max_retries=3, base_delay=1):
    for attempt in range(max_retries):
        try:
            return func()
        except Exception:
            if attempt == max_retries - 1:
                raise
            delay = base_delay * (2 ** attempt)
            time.sleep(delay)
```

## 오류 상태 흐름

```
정상 흐름:  START → operation → finalize → END

오류 흐름:  START → operation → [오류 감지] → error_handler → finalize → END

재시도:    START → attempt → [실패] → attempt → [성공] → success → END
```

## 실행 결과 예시

### Retry 패턴

```
테스트 1:
  ✗ 시도 1: 실패
  ✗ 시도 2: 실패
  ✓ 시도 3: 성공
  결과: 성공! (시도 3회)

테스트 2:
  ✗ 시도 1: 실패
  ✗ 시도 2: 실패
  ✗ 시도 3: 실패
  ✗ 시도 4: 실패
  ✗ 시도 5: 실패
  결과: 최대 재시도 초과
```

### Circuit Breaker

```
호출 1: 작업 성공
호출 2: 작업 실패 (failures: 1)
호출 3: 작업 실패 (failures: 2)
호출 4: 작업 실패 (failures: 3) → 임계값 도달
호출 5: 🔴 회로 차단 - 폴백 응답 사용
```

## 마무리

이것으로 LangGraph 기초부터 중급까지의 예제를 모두 살펴보았습니다!

### 학습 내용 요약

1. **기초**: 그래프 생성, 상태 관리, 체인, 조건부 분기
2. **중급**: 에이전트, 인간 개입, 병렬 처리, 서브그래프, 메모리, 스트리밍, 오류 처리

### 다음 단계

- [LangGraph 공식 문서](https://langchain-ai.github.io/langgraph/)
- [LangChain 공식 문서](https://python.langchain.com/)
- 실제 프로젝트에 적용해보기!
