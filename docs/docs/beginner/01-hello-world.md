---
sidebar_position: 1
---

# 01. Hello World

가장 간단한 LangGraph 그래프 예제입니다.

## 학습 목표

- StateGraph 생성
- 노드 추가
- 엣지 연결
- 그래프 컴파일 및 실행

## 핵심 개념

### StateGraph

LangGraph에서 모든 그래프는 `StateGraph`로 시작합니다. 상태의 타입을 지정하여 생성합니다.

### START와 END

- `START`: 그래프의 시작점
- `END`: 그래프의 종료점

## 전체 코드

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END


# 1. 상태 정의 (State Definition)
class State(TypedDict):
    message: str


# 2. 노드 함수 정의 (Node Function)
def say_hello(state: State) -> State:
    """인사 메시지를 생성하는 노드"""
    return {"message": "Hello, LangGraph!"}


# 3. 그래프 생성 (Graph Creation)
def create_graph():
    # StateGraph 인스턴스 생성
    graph = StateGraph(State)

    # 노드 추가
    graph.add_node("greeter", say_hello)

    # 엣지 연결: START -> greeter -> END
    graph.add_edge(START, "greeter")
    graph.add_edge("greeter", END)

    # 그래프 컴파일
    return graph.compile()


# 4. 실행 (Execution)
if __name__ == "__main__":
    # 그래프 생성
    app = create_graph()

    # 초기 상태로 실행
    result = app.invoke({"message": ""})

    print("=== Hello World 예제 ===")
    print(f"결과: {result['message']}")
```

## 실행 결과

```
=== Hello World 예제 ===
결과: Hello, LangGraph!
```

## 그래프 구조

```mermaid
graph TD
    START --> greeter
    greeter --> END
```

## 코드 설명

### 1. 상태 정의

```python
class State(TypedDict):
    message: str
```

`TypedDict`를 사용하여 그래프 전체에서 공유할 상태 구조를 정의합니다.

### 2. 노드 함수

```python
def say_hello(state: State) -> State:
    return {"message": "Hello, LangGraph!"}
```

노드 함수는 현재 상태를 받아 업데이트할 상태를 반환합니다.

### 3. 그래프 구성

```python
graph = StateGraph(State)
graph.add_node("greeter", say_hello)
graph.add_edge(START, "greeter")
graph.add_edge("greeter", END)
```

- `add_node`: 노드 추가
- `add_edge`: 노드 간 연결

### 4. 컴파일 및 실행

```python
app = graph.compile()
result = app.invoke({"message": ""})
```

`compile()`으로 실행 가능한 앱을 생성하고, `invoke()`로 실행합니다.

## 다음 단계

[02. Basic State](./02-basic-state)에서 상태 관리에 대해 더 자세히 알아봅니다.
