"""
LangGraph 예제 07: Human in the Loop (인간 개입)
실행 중 사람의 승인이나 입력을 받는 패턴

이 예제에서 배우는 것:
- interrupt_before/after 사용법
- 체크포인트를 통한 실행 중단 및 재개
- 사람의 승인 프로세스 구현
"""

from typing import TypedDict, Annotated, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
import operator


class ApprovalState(TypedDict):
    task: str
    amount: float
    status: str
    approver: str
    logs: Annotated[list[str], operator.add]


# === 노드 함수 ===
def submit_request(state: ApprovalState) -> ApprovalState:
    """요청 제출"""
    return {
        "status": "PENDING",
        "logs": [f"📝 요청 제출: {state['task']} (금액: {state['amount']:,}원)"],
    }


def check_auto_approval(state: ApprovalState) -> Literal["auto", "manual"]:
    """자동 승인 여부 확인"""
    # 100만원 미만은 자동 승인
    if state["amount"] < 1_000_000:
        return "auto"
    return "manual"


def auto_approve(state: ApprovalState) -> ApprovalState:
    """자동 승인 처리"""
    return {
        "status": "AUTO_APPROVED",
        "approver": "SYSTEM",
        "logs": ["✅ 자동 승인됨 (100만원 미만)"],
    }


def wait_for_approval(state: ApprovalState) -> ApprovalState:
    """
    수동 승인 대기
    이 노드에서 interrupt가 발생하여 사람의 입력을 기다림
    """
    return {
        "status": "WAITING_APPROVAL",
        "logs": ["⏳ 관리자 승인 대기 중..."],
    }


def process_approval(state: ApprovalState) -> ApprovalState:
    """승인 결과 처리"""
    if state["status"] == "APPROVED":
        return {
            "logs": [f"✅ 승인 완료 (승인자: {state['approver']})"],
        }
    elif state["status"] == "REJECTED":
        return {
            "logs": [f"❌ 거부됨 (처리자: {state['approver']})"],
        }
    return {"logs": ["⚠️ 알 수 없는 상태"]}


def execute_task(state: ApprovalState) -> ApprovalState:
    """작업 실행"""
    if "APPROVED" in state["status"]:
        return {
            "status": "COMPLETED",
            "logs": [f"🚀 작업 실행 완료: {state['task']}"],
        }
    return {
        "status": "CANCELLED",
        "logs": ["🛑 작업 취소됨"],
    }


def create_approval_graph():
    graph = StateGraph(ApprovalState)

    # 노드 추가
    graph.add_node("submit", submit_request)
    graph.add_node("auto_approve", auto_approve)
    graph.add_node("wait_approval", wait_for_approval)
    graph.add_node("process_approval", process_approval)
    graph.add_node("execute", execute_task)

    # 엣지 구성
    graph.add_edge(START, "submit")

    # 금액에 따른 분기
    graph.add_conditional_edges(
        "submit",
        check_auto_approval,
        {
            "auto": "auto_approve",
            "manual": "wait_approval",
        },
    )

    graph.add_edge("auto_approve", "execute")
    graph.add_edge("wait_approval", "process_approval")
    graph.add_edge("process_approval", "execute")
    graph.add_edge("execute", END)

    # 체크포인터 설정 (메모리 기반)
    checkpointer = MemorySaver()

    # wait_approval 노드 실행 후 중단 (interrupt_after)
    return graph.compile(
        checkpointer=checkpointer,
        interrupt_after=["wait_approval"],
    )


def simulate_human_approval(app, thread_id: str, approved: bool, approver: str):
    """사람의 승인을 시뮬레이션"""
    config = {"configurable": {"thread_id": thread_id}}

    # 현재 상태 가져오기
    current_state = app.get_state(config)

    # 승인/거부에 따라 상태 업데이트
    if approved:
        new_status = "APPROVED"
    else:
        new_status = "REJECTED"

    # 상태 업데이트하여 재개
    app.update_state(
        config,
        {
            "status": new_status,
            "approver": approver,
        },
    )

    # 실행 재개
    return app.invoke(None, config)


if __name__ == "__main__":
    print("=== Human in the Loop 예제 ===\n")

    app = create_approval_graph()

    # === 테스트 1: 자동 승인 (100만원 미만) ===
    print("--- 테스트 1: 자동 승인 (50만원) ---")
    config1 = {"configurable": {"thread_id": "test-1"}}
    result1 = app.invoke(
        {
            "task": "사무용품 구매",
            "amount": 500_000,
            "status": "",
            "approver": "",
            "logs": [],
        },
        config1,
    )
    for log in result1["logs"]:
        print(f"  {log}")
    print(f"  최종 상태: {result1['status']}\n")

    # === 테스트 2: 수동 승인 (100만원 이상) - 승인 ===
    print("--- 테스트 2: 수동 승인 (200만원) - 승인됨 ---")
    config2 = {"configurable": {"thread_id": "test-2"}}

    # 1단계: 요청 제출 후 중단
    result2 = app.invoke(
        {
            "task": "서버 장비 구매",
            "amount": 2_000_000,
            "status": "",
            "approver": "",
            "logs": [],
        },
        config2,
    )
    print("  [1단계: 요청 제출 및 승인 대기]")
    for log in result2["logs"]:
        print(f"    {log}")

    # 2단계: 관리자 승인
    print("  [2단계: 관리자 승인]")
    result2 = simulate_human_approval(app, "test-2", approved=True, approver="김팀장")
    for log in result2["logs"][2:]:  # 새로운 로그만
        print(f"    {log}")
    print(f"  최종 상태: {result2['status']}\n")

    # === 테스트 3: 수동 승인 (100만원 이상) - 거부 ===
    print("--- 테스트 3: 수동 승인 (300만원) - 거부됨 ---")
    config3 = {"configurable": {"thread_id": "test-3"}}

    # 1단계: 요청 제출 후 중단
    result3 = app.invoke(
        {
            "task": "고급 의자 구매",
            "amount": 3_000_000,
            "status": "",
            "approver": "",
            "logs": [],
        },
        config3,
    )
    print("  [1단계: 요청 제출 및 승인 대기]")
    for log in result3["logs"]:
        print(f"    {log}")

    # 2단계: 관리자 거부
    print("  [2단계: 관리자 거부]")
    result3 = simulate_human_approval(app, "test-3", approved=False, approver="박부장")
    for log in result3["logs"][2:]:  # 새로운 로그만
        print(f"    {log}")
    print(f"  최종 상태: {result3['status']}")

    # 그래프 구조
    print("\n=== 그래프 구조 (Mermaid) ===")
    print(app.get_graph().draw_mermaid())
