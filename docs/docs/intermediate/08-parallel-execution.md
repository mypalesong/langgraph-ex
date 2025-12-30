---
sidebar_position: 3
---

# 08. Parallel Execution (병렬 실행)

여러 노드를 동시에 실행하는 패턴입니다.

## 학습 목표

- Send API를 사용한 동적 병렬 실행
- Fan-out/Fan-in 패턴
- 병렬 결과 수집 및 합산
- Map-Reduce 패턴

## 핵심 개념

### 정적 병렬 실행

여러 노드로 동시에 분기하여 병렬 실행합니다.

```python
graph.add_edge(START, "task_a")
graph.add_edge(START, "task_b")
graph.add_edge(START, "task_c")
```

### Send API (동적 병렬)

런타임에 동적으로 병렬 작업을 생성합니다.

```python
from langgraph.types import Send

def router(state) -> list[Send]:
    return [Send("process", {"item": item}) for item in state["items"]]
```

## 정적 병렬 실행

```python
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
import operator


class ParallelState(TypedDict):
    input_data: str
    results: Annotated[list[str], operator.add]
    final_result: str


def task_a(state: ParallelState) -> ParallelState:
    """작업 A: 대문자 변환"""
    result = state["input_data"].upper()
    return {"results": [f"A: {result}"]}


def task_b(state: ParallelState) -> ParallelState:
    """작업 B: 단어 수 카운트"""
    word_count = len(state["input_data"].split())
    return {"results": [f"B: {word_count}개 단어"]}


def task_c(state: ParallelState) -> ParallelState:
    """작업 C: 글자 수 카운트"""
    char_count = len(state["input_data"])
    return {"results": [f"C: {char_count}개 글자"]}


def aggregate(state: ParallelState) -> ParallelState:
    """결과 집계"""
    combined = " | ".join(state["results"])
    return {"final_result": f"[집계] {combined}"}


def create_parallel_graph():
    graph = StateGraph(ParallelState)

    graph.add_node("task_a", task_a)
    graph.add_node("task_b", task_b)
    graph.add_node("task_c", task_c)
    graph.add_node("aggregate", aggregate)

    # 병렬 분기
    graph.add_edge(START, "task_a")
    graph.add_edge(START, "task_b")
    graph.add_edge(START, "task_c")

    # 합류
    graph.add_edge("task_a", "aggregate")
    graph.add_edge("task_b", "aggregate")
    graph.add_edge("task_c", "aggregate")

    graph.add_edge("aggregate", END)

    return graph.compile()
```

## 그래프 구조 (Fan-out/Fan-in)

```mermaid
graph TD
    START --> task_a
    START --> task_b
    START --> task_c
    task_a --> aggregate
    task_b --> aggregate
    task_c --> aggregate
    aggregate --> END
```

## 동적 병렬 실행 (Send API)

```python
from langgraph.types import Send


class DynamicState(TypedDict):
    items: list[str]
    processed: Annotated[list[str], operator.add]


class ItemState(TypedDict):
    item: str
    processed: Annotated[list[str], operator.add]


def router(state: DynamicState) -> list[Send]:
    """각 아이템을 병렬로 처리하도록 Send 생성"""
    return [
        Send("process_item", {"item": item, "processed": []})
        for item in state["items"]
    ]


def process_item(state: ItemState) -> ItemState:
    """개별 아이템 처리"""
    processed = f"[처리됨: {state['item'].upper()}]"
    return {"processed": [processed]}


def create_dynamic_graph():
    graph = StateGraph(DynamicState)

    graph.add_node("process_item", process_item)

    # Send API로 동적 분기
    graph.add_conditional_edges(START, router, ["process_item"])
    graph.add_edge("process_item", END)

    return graph.compile()
```

## Map-Reduce 패턴

```python
class MapReduceState(TypedDict):
    numbers: list[int]
    mapped: Annotated[list[int], operator.add]
    reduced: int


def map_router(state: MapReduceState) -> list[Send]:
    """숫자들을 병렬로 map 처리"""
    return [
        Send("map_node", {"number": n, "mapped": []})
        for n in state["numbers"]
    ]


def map_node(state) -> dict:
    """Map: 각 숫자를 제곱"""
    return {"mapped": [state["number"] ** 2]}


def reduce_node(state: MapReduceState) -> MapReduceState:
    """Reduce: 모든 결과를 합산"""
    return {"reduced": sum(state["mapped"])}
```

## 실행 결과

### 정적 병렬

```
입력: 'Hello LangGraph World'
결과: ['A: HELLO LANGGRAPH WORLD', 'B: 3개 단어', 'C: 21개 글자']
집계: [집계] A: HELLO LANGGRAPH WORLD | B: 3개 단어 | C: 21개 글자
소요 시간: 0.1초 (병렬 실행)
```

### Map-Reduce

```
입력 숫자: [1, 2, 3, 4, 5]
Map (제곱): [1, 4, 9, 16, 25]
Reduce (합계): 55
```

## 성능 비교

| 방식 | 작업 3개 (각 0.1초) | 총 시간 |
|------|---------------------|---------|
| 순차 실행 | A → B → C | ~0.3초 |
| 병렬 실행 | A, B, C 동시 | ~0.1초 |

## 활용 사례

- **데이터 처리**: 여러 소스에서 동시 수집
- **API 호출**: 다중 API 병렬 호출
- **분석**: 여러 관점에서 동시 분석
- **검증**: 다중 검증 규칙 병렬 확인

## 다음 단계

[09. Subgraphs](./09-subgraphs)에서 서브그래프를 활용한 모듈화를 배웁니다.
