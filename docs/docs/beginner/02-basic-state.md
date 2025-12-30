---
sidebar_position: 2
---

# 02. Basic State (상태 관리 기초)

상태(State)의 구조와 업데이트 방식을 이해합니다.

## 학습 목표

- TypedDict를 사용한 상태 정의
- 상태 업데이트 방식
- 여러 필드를 가진 상태 관리
- Annotated를 사용한 리듀서(Reducer)

## 핵심 개념

### 기본 상태 업데이트 (덮어쓰기)

기본적으로 노드가 반환하는 값은 기존 값을 **덮어씁니다**.

```python
class BasicState(TypedDict):
    count: int

def increment(state: BasicState) -> BasicState:
    # 반환된 값이 기존 count를 덮어씀
    return {"count": state["count"] + 1}
```

### 리듀서를 사용한 상태 업데이트 (누적)

`Annotated`와 `operator`를 사용하여 값을 **누적**할 수 있습니다.

```python
from typing import Annotated
import operator

class ReducerState(TypedDict):
    count: Annotated[int, operator.add]  # 더하기
    items: Annotated[list[str], operator.add]  # 리스트 확장
```

## 전체 코드

```python
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
import operator


# 1. 기본 상태 정의
class BasicState(TypedDict):
    name: str
    count: int
    items: list[str]


# 2. Annotated를 사용한 리듀서 상태 정의
class ReducerState(TypedDict):
    name: str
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


# === 리듀서 상태 예제 ===
def add_count_reducer(state: ReducerState) -> ReducerState:
    """리듀서를 사용하여 카운트 추가"""
    return {"count": 5}  # 기존 값에 5가 더해짐


def add_items_reducer(state: ReducerState) -> ReducerState:
    """리듀서를 사용하여 아이템 추가"""
    return {"items": ["item_from_reducer"]}  # 기존 리스트에 확장됨
```

## 실행 결과

### 기본 상태 (덮어쓰기 방식)

```
초기 상태: {'name': 'LangGraph', 'count': 0, 'items': ['initial_item']}
최종 상태: {'name': 'Hello, LangGraph!', 'count': 1, 'items': ['initial_item', 'new_item']}
```

### 리듀서 상태 (누적 방식)

```
초기 상태: {'name': 'Test', 'count': 10, 'items': ['existing_item']}
최종 상태: {'name': 'Test', 'count': 15, 'items': ['existing_item', 'item_from_reducer']}
→ count: 10 + 5 = 15
→ items: ['existing_item'] + ['item_from_reducer']
```

## 리듀서 타입

| 리듀서 | 설명 | 예시 |
|--------|------|------|
| `operator.add` | 숫자 더하기 / 리스트 확장 | `5 + 3 = 8`, `[a] + [b] = [a, b]` |
| 커스텀 함수 | 원하는 로직 정의 | `lambda old, new: max(old, new)` |

## 커스텀 리듀서 예제

```python
def merge_dicts(old: dict, new: dict) -> dict:
    """딕셔너리 병합 리듀서"""
    return {**old, **new}

class CustomState(TypedDict):
    config: Annotated[dict, merge_dicts]
```

## 주의사항

- 리듀서가 없는 필드는 **전체 값이 교체**됩니다
- `Annotated[list, operator.add]`는 리스트를 **확장(extend)** 합니다
- 부분 업데이트만 반환해도 됩니다 (나머지 필드는 유지)

## 다음 단계

[03. Simple Chain](./03-simple-chain)에서 여러 노드를 순차적으로 연결하는 방법을 배웁니다.
