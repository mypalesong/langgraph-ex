---
sidebar_position: 4
---

# 04. Conditional Branching (조건부 분기)

조건에 따라 다른 경로로 분기하는 패턴입니다.

## 학습 목표

- `add_conditional_edges` 사용법
- 라우팅 함수 정의
- 여러 분기 경로 설정

## 핵심 개념

### add_conditional_edges

상태를 기반으로 다음에 실행할 노드를 동적으로 결정합니다.

```python
graph.add_conditional_edges(
    "source_node",     # 출발 노드
    routing_function,  # 라우팅 함수
    {                  # 반환값 -> 도착 노드 매핑
        "path_a": "node_a",
        "path_b": "node_b",
    }
)
```

### 라우팅 함수

`Literal` 타입을 반환하여 다음 경로를 결정합니다.

```python
from typing import Literal

def router(state: State) -> Literal["path_a", "path_b"]:
    if state["condition"]:
        return "path_a"
    return "path_b"
```

## 전체 코드

```python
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


# 초기 분류 노드
def categorize(state: BranchState) -> BranchState:
    return {"category": "분류 시작"}


# 각 분기별 처리 노드
def handle_low(state: BranchState) -> BranchState:
    return {
        "category": "LOW",
        "result": f"값 {state['value']}은(는) 낮음 범위입니다. (0-29)",
    }


def handle_medium(state: BranchState) -> BranchState:
    return {
        "category": "MEDIUM",
        "result": f"값 {state['value']}은(는) 중간 범위입니다. (30-69)",
    }


def handle_high(state: BranchState) -> BranchState:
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

    # 엣지 구성
    graph.add_edge(START, "categorize")

    # 조건부 분기
    graph.add_conditional_edges(
        "categorize",
        route_by_value,
        {
            "low": "low",
            "medium": "medium",
            "high": "high",
        },
    )

    # 모든 분기가 finalize로 합류
    graph.add_edge("low", "finalize")
    graph.add_edge("medium", "finalize")
    graph.add_edge("high", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile()
```

## 실행 결과

```
--- 입력 값: 15 ---
카테고리: LOW
결과: [완료] 값 15은(는) 낮음 범위입니다. (0-29)

--- 입력 값: 45 ---
카테고리: MEDIUM
결과: [완료] 값 45은(는) 중간 범위입니다. (30-69)

--- 입력 값: 85 ---
카테고리: HIGH
결과: [완료] 값 85은(는) 높음 범위입니다. (70-100)
```

## 그래프 구조

```mermaid
graph TD
    START --> categorize
    categorize -->|low| low
    categorize -->|medium| medium
    categorize -->|high| high
    low --> finalize
    medium --> finalize
    high --> finalize
    finalize --> END
```

## 분기 패턴 활용 예시

### 1. 에러 처리 분기

```python
def error_router(state) -> Literal["success", "error"]:
    if state.get("error"):
        return "error"
    return "success"
```

### 2. 인증 분기

```python
def auth_router(state) -> Literal["authenticated", "anonymous"]:
    if state.get("user_id"):
        return "authenticated"
    return "anonymous"
```

### 3. A/B 테스트

```python
import random

def ab_test_router(state) -> Literal["variant_a", "variant_b"]:
    return "variant_a" if random.random() < 0.5 else "variant_b"
```

## 다음 단계

[05. Multiple Nodes](./05-multiple-nodes)에서 더 복잡한 노드 구성을 배웁니다.
