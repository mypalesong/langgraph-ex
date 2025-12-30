"""
LangGraph 예제 04: Conditional Branching (조건부 분기)
조건에 따라 다른 경로로 분기하는 패턴

이 예제에서 배우는 것:
- add_conditional_edges 사용법
- 라우팅 함수 정의
- 여러 분기 경로 설정
"""

from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END


class BranchState(TypedDict):
    value: int
    category: str
    result: str


# 라우팅 함수: 조건에 따라 다음 노드 결정
def route_by_value(state: BranchState) -> Literal["low", "medium", "high"]:
    """값에 따라 분기 결정"""
    value = state["value"]
    if value < 30:
        return "low"
    elif value < 70:
        return "medium"
    else:
        return "high"


# 각 분기별 처리 노드
def categorize(state: BranchState) -> BranchState:
    """초기 분류 노드"""
    return {"category": "분류 시작"}


def handle_low(state: BranchState) -> BranchState:
    """낮은 값 처리"""
    return {
        "category": "LOW",
        "result": f"값 {state['value']}은(는) 낮음 범위입니다. (0-29)",
    }


def handle_medium(state: BranchState) -> BranchState:
    """중간 값 처리"""
    return {
        "category": "MEDIUM",
        "result": f"값 {state['value']}은(는) 중간 범위입니다. (30-69)",
    }


def handle_high(state: BranchState) -> BranchState:
    """높은 값 처리"""
    return {
        "category": "HIGH",
        "result": f"값 {state['value']}은(는) 높음 범위입니다. (70-100)",
    }


def finalize(state: BranchState) -> BranchState:
    """최종 처리 (모든 분기가 합류)"""
    return {"result": f"[완료] {state['result']}"}


def create_branch_graph():
    graph = StateGraph(BranchState)

    # 노드 추가
    graph.add_node("categorize", categorize)
    graph.add_node("low", handle_low)
    graph.add_node("medium", handle_medium)
    graph.add_node("high", handle_high)
    graph.add_node("finalize", finalize)

    # START -> categorize
    graph.add_edge(START, "categorize")

    # categorize에서 조건부 분기
    graph.add_conditional_edges(
        "categorize",  # 출발 노드
        route_by_value,  # 라우팅 함수
        {
            # 라우팅 함수 반환값 -> 도착 노드 매핑
            "low": "low",
            "medium": "medium",
            "high": "high",
        },
    )

    # 모든 분기 -> finalize -> END
    graph.add_edge("low", "finalize")
    graph.add_edge("medium", "finalize")
    graph.add_edge("high", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile()


if __name__ == "__main__":
    print("=== Conditional Branching 예제 ===\n")

    app = create_branch_graph()

    # 다양한 값으로 테스트
    test_values = [15, 45, 85]

    for value in test_values:
        print(f"--- 입력 값: {value} ---")
        result = app.invoke({"value": value, "category": "", "result": ""})
        print(f"카테고리: {result['category']}")
        print(f"결과: {result['result']}")
        print()

    # 그래프 구조 출력
    print("=== 그래프 구조 (Mermaid) ===")
    print(app.get_graph().draw_mermaid())
