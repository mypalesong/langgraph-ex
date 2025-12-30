"""
LangGraph 예제 02: Basic State (상태 관리 기초)
상태(State)의 구조와 업데이트 방식 이해

이 예제에서 배우는 것:
- TypedDict를 사용한 상태 정의
- 상태 업데이트 방식
- 여러 필드를 가진 상태 관리
- Annotated를 사용한 리듀서(Reducer)
"""

from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
import operator


# 1. 기본 상태 정의
class BasicState(TypedDict):
    name: str
    count: int
    items: list[str]


# 2. Annotated를 사용한 리듀서 상태 정의
# 리듀서: 상태 업데이트 시 값을 어떻게 합칠지 정의
class ReducerState(TypedDict):
    name: str
    # operator.add: 숫자는 더하기, 리스트는 확장(extend)
    count: Annotated[int, operator.add]
    items: Annotated[list[str], operator.add]


# === 기본 상태 예제 ===
def update_name(state: BasicState) -> BasicState:
    """이름을 업데이트하는 노드"""
    return {"name": f"Hello, {state['name']}!"}


def increment_count(state: BasicState) -> BasicState:
    """카운트를 증가시키는 노드 (기본: 덮어쓰기)"""
    return {"count": state["count"] + 1}


def add_item(state: BasicState) -> BasicState:
    """아이템을 추가하는 노드 (기본: 덮어쓰기)"""
    new_items = state["items"] + ["new_item"]
    return {"items": new_items}


def create_basic_graph():
    graph = StateGraph(BasicState)

    graph.add_node("update_name", update_name)
    graph.add_node("increment", increment_count)
    graph.add_node("add_item", add_item)

    graph.add_edge(START, "update_name")
    graph.add_edge("update_name", "increment")
    graph.add_edge("increment", "add_item")
    graph.add_edge("add_item", END)

    return graph.compile()


# === 리듀서 상태 예제 ===
def add_count_reducer(state: ReducerState) -> ReducerState:
    """리듀서를 사용하여 카운트 추가"""
    # 반환값이 기존 값에 더해짐 (operator.add)
    return {"count": 5}


def add_items_reducer(state: ReducerState) -> ReducerState:
    """리듀서를 사용하여 아이템 추가"""
    # 리스트가 기존 리스트에 확장됨 (operator.add)
    return {"items": ["item_from_reducer"]}


def create_reducer_graph():
    graph = StateGraph(ReducerState)

    graph.add_node("add_count", add_count_reducer)
    graph.add_node("add_items", add_items_reducer)

    graph.add_edge(START, "add_count")
    graph.add_edge("add_count", "add_items")
    graph.add_edge("add_items", END)

    return graph.compile()


if __name__ == "__main__":
    # === 기본 상태 테스트 ===
    print("=== 기본 상태 (덮어쓰기 방식) ===")
    basic_app = create_basic_graph()

    initial_state = {
        "name": "LangGraph",
        "count": 0,
        "items": ["initial_item"],
    }

    result = basic_app.invoke(initial_state)
    print(f"초기 상태: {initial_state}")
    print(f"최종 상태: {result}")

    # === 리듀서 상태 테스트 ===
    print("\n=== 리듀서 상태 (누적 방식) ===")
    reducer_app = create_reducer_graph()

    initial_reducer_state = {
        "name": "Test",
        "count": 10,
        "items": ["existing_item"],
    }

    result = reducer_app.invoke(initial_reducer_state)
    print(f"초기 상태: {initial_reducer_state}")
    print(f"최종 상태: {result}")
    print("→ count: 10 + 5 = 15")
    print("→ items: ['existing_item'] + ['item_from_reducer']")
