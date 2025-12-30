"""
LangGraph 예제 08: Parallel Execution (병렬 실행)
여러 노드를 동시에 실행하는 패턴

이 예제에서 배우는 것:
- Send API를 사용한 동적 병렬 실행
- Fan-out/Fan-in 패턴
- 병렬 결과 수집 및 합산
"""

from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
import operator
import time


# === 기본 병렬 실행 (정적 분기) ===
class ParallelState(TypedDict):
    input_data: str
    results: Annotated[list[str], operator.add]
    final_result: str


def task_a(state: ParallelState) -> ParallelState:
    """작업 A: 대문자 변환"""
    time.sleep(0.1)  # 작업 시뮬레이션
    result = state["input_data"].upper()
    return {"results": [f"A: {result}"]}


def task_b(state: ParallelState) -> ParallelState:
    """작업 B: 단어 수 카운트"""
    time.sleep(0.1)
    word_count = len(state["input_data"].split())
    return {"results": [f"B: {word_count}개 단어"]}


def task_c(state: ParallelState) -> ParallelState:
    """작업 C: 글자 수 카운트"""
    time.sleep(0.1)
    char_count = len(state["input_data"])
    return {"results": [f"C: {char_count}개 글자"]}


def aggregate_results(state: ParallelState) -> ParallelState:
    """결과 집계"""
    combined = " | ".join(state["results"])
    return {"final_result": f"[집계 완료] {combined}"}


def create_parallel_graph():
    """정적 병렬 그래프 생성"""
    graph = StateGraph(ParallelState)

    # 노드 추가
    graph.add_node("task_a", task_a)
    graph.add_node("task_b", task_b)
    graph.add_node("task_c", task_c)
    graph.add_node("aggregate", aggregate_results)

    # 병렬 분기: START에서 세 작업으로 동시 분기
    graph.add_edge(START, "task_a")
    graph.add_edge(START, "task_b")
    graph.add_edge(START, "task_c")

    # 모든 작업이 aggregate로 합류
    graph.add_edge("task_a", "aggregate")
    graph.add_edge("task_b", "aggregate")
    graph.add_edge("task_c", "aggregate")

    graph.add_edge("aggregate", END)

    return graph.compile()


# === 동적 병렬 실행 (Send API) ===
class DynamicState(TypedDict):
    items: list[str]
    processed: Annotated[list[str], operator.add]


class ItemState(TypedDict):
    item: str
    processed: Annotated[list[str], operator.add]


def router(state: DynamicState) -> list[Send]:
    """각 아이템을 병렬로 처리하도록 Send 생성"""
    return [Send("process_item", {"item": item, "processed": []}) for item in state["items"]]


def process_item(state: ItemState) -> ItemState:
    """개별 아이템 처리"""
    item = state["item"]
    # 각 아이템별 다른 처리
    processed = f"[처리됨: {item.upper()}]"
    return {"processed": [processed]}


def collect_results(state: DynamicState) -> DynamicState:
    """모든 결과 수집"""
    return {}  # processed는 이미 리듀서로 수집됨


def create_dynamic_parallel_graph():
    """동적 병렬 그래프 생성 (Send API)"""
    graph = StateGraph(DynamicState)

    graph.add_node("process_item", process_item)
    graph.add_node("collect", collect_results)

    # Send API를 사용한 동적 분기
    graph.add_conditional_edges(START, router, ["process_item"])

    graph.add_edge("process_item", "collect")
    graph.add_edge("collect", END)

    return graph.compile()


# === Map-Reduce 패턴 ===
class MapReduceState(TypedDict):
    numbers: list[int]
    mapped: Annotated[list[int], operator.add]
    reduced: int


class NumberState(TypedDict):
    number: int
    mapped: Annotated[list[int], operator.add]


def map_router(state: MapReduceState) -> list[Send]:
    """숫자들을 병렬로 map 처리"""
    return [Send("map_node", {"number": n, "mapped": []}) for n in state["numbers"]]


def map_node(state: NumberState) -> NumberState:
    """Map: 각 숫자를 제곱"""
    squared = state["number"] ** 2
    return {"mapped": [squared]}


def reduce_node(state: MapReduceState) -> MapReduceState:
    """Reduce: 모든 결과를 합산"""
    total = sum(state["mapped"])
    return {"reduced": total}


def create_map_reduce_graph():
    """Map-Reduce 패턴 그래프"""
    graph = StateGraph(MapReduceState)

    graph.add_node("map_node", map_node)
    graph.add_node("reduce", reduce_node)

    graph.add_conditional_edges(START, map_router, ["map_node"])
    graph.add_edge("map_node", "reduce")
    graph.add_edge("reduce", END)

    return graph.compile()


if __name__ == "__main__":
    print("=== Parallel Execution 예제 ===\n")

    # === 테스트 1: 정적 병렬 실행 ===
    print("--- 테스트 1: 정적 병렬 실행 ---")
    parallel_app = create_parallel_graph()

    start_time = time.time()
    result = parallel_app.invoke(
        {
            "input_data": "Hello LangGraph World",
            "results": [],
            "final_result": "",
        }
    )
    elapsed = time.time() - start_time

    print(f"입력: 'Hello LangGraph World'")
    print(f"결과: {result['results']}")
    print(f"집계: {result['final_result']}")
    print(f"소요 시간: {elapsed:.3f}초 (병렬 실행으로 ~0.1초)")
    print()

    # === 테스트 2: 동적 병렬 실행 (Send API) ===
    print("--- 테스트 2: 동적 병렬 실행 (Send API) ---")
    dynamic_app = create_dynamic_parallel_graph()

    result = dynamic_app.invoke(
        {
            "items": ["apple", "banana", "cherry", "date"],
            "processed": [],
        }
    )
    print(f"입력 아이템: ['apple', 'banana', 'cherry', 'date']")
    print(f"처리된 결과: {result['processed']}")
    print()

    # === 테스트 3: Map-Reduce 패턴 ===
    print("--- 테스트 3: Map-Reduce 패턴 ---")
    mapreduce_app = create_map_reduce_graph()

    numbers = [1, 2, 3, 4, 5]
    result = mapreduce_app.invoke(
        {
            "numbers": numbers,
            "mapped": [],
            "reduced": 0,
        }
    )
    print(f"입력 숫자: {numbers}")
    print(f"Map (제곱): {result['mapped']}")
    print(f"Reduce (합계): {result['reduced']}")
    print(f"검증: 1² + 2² + 3² + 4² + 5² = {sum(n**2 for n in numbers)}")

    # 그래프 구조
    print("\n=== 정적 병렬 그래프 구조 (Mermaid) ===")
    print(parallel_app.get_graph().draw_mermaid())
