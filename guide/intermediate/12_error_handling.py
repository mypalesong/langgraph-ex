"""
LangGraph 예제 12: Error Handling (오류 처리)
그래프 실행 중 발생하는 오류를 처리하는 패턴

이 예제에서 배우는 것:
- 노드 내 예외 처리
- 오류 복구 전략
- 재시도 로직 구현
- 폴백(fallback) 패턴
"""

from typing import TypedDict, Annotated, Literal
from langgraph.graph import StateGraph, START, END
import operator
import random


class ErrorState(TypedDict):
    input: str
    retry_count: int
    max_retries: int
    error_message: str
    result: str
    logs: Annotated[list[str], operator.add]


# === 기본 오류 처리 ===
def risky_operation(state: ErrorState) -> ErrorState:
    """실패할 수 있는 작업"""
    # 랜덤하게 실패 (50% 확률)
    if random.random() < 0.5:
        raise ValueError("작업 실패: 랜덤 오류 발생")

    return {
        "result": f"성공: {state['input']} 처리됨",
        "logs": ["✓ 작업 성공"],
    }


def safe_operation(state: ErrorState) -> ErrorState:
    """오류를 내부에서 처리하는 안전한 작업"""
    try:
        # 실패할 수 있는 작업
        if random.random() < 0.5:
            raise ValueError("내부 오류")

        return {
            "result": f"성공: {state['input']} 처리됨",
            "error_message": "",
            "logs": ["✓ 안전한 작업 성공"],
        }
    except Exception as e:
        # 오류를 상태에 기록
        return {
            "error_message": str(e),
            "logs": [f"⚠️ 오류 발생: {e}"],
        }


def check_error(state: ErrorState) -> Literal["success", "error"]:
    """오류 여부 확인"""
    if state.get("error_message"):
        return "error"
    return "success"


def handle_error(state: ErrorState) -> ErrorState:
    """오류 처리"""
    return {
        "result": f"[폴백] 기본값 사용: '{state['input']}'",
        "logs": ["↪️ 폴백 처리 적용"],
    }


def finalize(state: ErrorState) -> ErrorState:
    """최종 처리"""
    return {"logs": ["🏁 처리 완료"]}


def create_basic_error_graph():
    """기본 오류 처리 그래프"""
    graph = StateGraph(ErrorState)

    graph.add_node("operation", safe_operation)
    graph.add_node("error_handler", handle_error)
    graph.add_node("finalize", finalize)

    graph.add_edge(START, "operation")

    graph.add_conditional_edges(
        "operation",
        check_error,
        {
            "success": "finalize",
            "error": "error_handler",
        },
    )

    graph.add_edge("error_handler", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile()


# === 재시도 패턴 ===
class RetryState(TypedDict):
    input: str
    attempt: int
    max_attempts: int
    success: bool
    result: str
    logs: Annotated[list[str], operator.add]


def attempt_operation(state: RetryState) -> RetryState:
    """재시도 가능한 작업"""
    attempt = state["attempt"] + 1

    # 시도 횟수가 늘어날수록 성공 확률 증가 (시뮬레이션)
    success_rate = 0.3 + (attempt * 0.2)

    if random.random() < success_rate:
        return {
            "attempt": attempt,
            "success": True,
            "result": f"성공! (시도 {attempt}회)",
            "logs": [f"✓ 시도 {attempt}: 성공"],
        }
    else:
        return {
            "attempt": attempt,
            "success": False,
            "logs": [f"✗ 시도 {attempt}: 실패"],
        }


def should_retry(state: RetryState) -> Literal["retry", "success", "give_up"]:
    """재시도 여부 결정"""
    if state["success"]:
        return "success"
    if state["attempt"] < state["max_attempts"]:
        return "retry"
    return "give_up"


def give_up(state: RetryState) -> RetryState:
    """최대 재시도 초과"""
    return {
        "result": f"실패: 최대 시도 횟수({state['max_attempts']}) 초과",
        "logs": ["❌ 모든 재시도 실패"],
    }


def success_handler(state: RetryState) -> RetryState:
    """성공 처리"""
    return {"logs": ["🎉 작업 완료"]}


def create_retry_graph():
    """재시도 그래프"""
    graph = StateGraph(RetryState)

    graph.add_node("attempt", attempt_operation)
    graph.add_node("success", success_handler)
    graph.add_node("give_up", give_up)

    graph.add_edge(START, "attempt")

    graph.add_conditional_edges(
        "attempt",
        should_retry,
        {
            "retry": "attempt",  # 자기 자신으로 루프
            "success": "success",
            "give_up": "give_up",
        },
    )

    graph.add_edge("success", END)
    graph.add_edge("give_up", END)

    return graph.compile()


# === Circuit Breaker 패턴 ===
class CircuitState(TypedDict):
    input: str
    failures: int
    failure_threshold: int
    circuit_open: bool
    result: str
    logs: Annotated[list[str], operator.add]


def check_circuit(state: CircuitState) -> Literal["open", "closed"]:
    """회로 상태 확인"""
    if state["circuit_open"] or state["failures"] >= state["failure_threshold"]:
        return "open"
    return "closed"


def circuit_closed_operation(state: CircuitState) -> CircuitState:
    """정상 작업 (회로 닫힘)"""
    # 50% 확률로 실패
    if random.random() < 0.5:
        return {
            "failures": state["failures"] + 1,
            "result": "",
            "logs": ["⚡ 작업 실패, 실패 카운트 증가"],
        }

    return {
        "failures": 0,  # 성공 시 리셋
        "result": f"성공: {state['input']}",
        "logs": ["✓ 작업 성공"],
    }


def circuit_open_fallback(state: CircuitState) -> CircuitState:
    """회로 열림 시 폴백"""
    return {
        "circuit_open": True,
        "result": "[Circuit Open] 폴백 응답 사용",
        "logs": [f"🔴 회로 차단: 실패 {state['failures']}회 이상"],
    }


def create_circuit_breaker_graph():
    """Circuit Breaker 그래프"""
    graph = StateGraph(CircuitState)

    graph.add_node("normal", circuit_closed_operation)
    graph.add_node("fallback", circuit_open_fallback)

    graph.add_conditional_edges(
        START,
        check_circuit,
        {
            "closed": "normal",
            "open": "fallback",
        },
    )

    graph.add_edge("normal", END)
    graph.add_edge("fallback", END)

    return graph.compile()


if __name__ == "__main__":
    print("=== Error Handling 예제 ===\n")
    random.seed(42)  # 재현 가능한 결과를 위해

    # === 테스트 1: 기본 오류 처리 ===
    print("--- 테스트 1: 기본 오류 처리 (폴백 패턴) ---")
    basic_app = create_basic_error_graph()

    for i in range(3):
        random.seed(i)  # 다른 결과를 위해
        result = basic_app.invoke(
            {
                "input": f"테스트-{i+1}",
                "retry_count": 0,
                "max_retries": 3,
                "error_message": "",
                "result": "",
                "logs": [],
            }
        )
        print(f"  실행 {i+1}:")
        for log in result["logs"]:
            print(f"    {log}")
        print(f"    결과: {result['result']}\n")

    # === 테스트 2: 재시도 패턴 ===
    print("--- 테스트 2: 재시도 패턴 ---")
    retry_app = create_retry_graph()

    for i in range(2):
        random.seed(i * 10)
        result = retry_app.invoke(
            {
                "input": f"재시도-테스트-{i+1}",
                "attempt": 0,
                "max_attempts": 5,
                "success": False,
                "result": "",
                "logs": [],
            }
        )
        print(f"  테스트 {i+1}:")
        for log in result["logs"]:
            print(f"    {log}")
        print(f"    결과: {result['result']}\n")

    # === 테스트 3: Circuit Breaker 패턴 ===
    print("--- 테스트 3: Circuit Breaker 패턴 ---")
    circuit_app = create_circuit_breaker_graph()

    # 연속 호출로 회로 차단 시뮬레이션
    state = {
        "input": "circuit-test",
        "failures": 0,
        "failure_threshold": 3,
        "circuit_open": False,
        "result": "",
        "logs": [],
    }

    for i in range(5):
        random.seed(100 + i)
        result = circuit_app.invoke(state)
        print(f"  호출 {i+1}:")
        for log in result["logs"]:
            print(f"    {log}")
        print(f"    결과: {result['result']}")
        print(f"    실패 누적: {result['failures']}, 회로 상태: {'Open' if result['circuit_open'] else 'Closed'}\n")

        # 다음 호출을 위해 상태 업데이트
        state = result

    # 그래프 구조
    print("=== 재시도 그래프 구조 (Mermaid) ===")
    print(retry_app.get_graph().draw_mermaid())
