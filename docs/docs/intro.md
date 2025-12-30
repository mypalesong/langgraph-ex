---
sidebar_position: 1
slug: /
---

# LangGraph 예제 가이드

LangGraph를 기초부터 중급까지 단계별로 학습할 수 있는 예제 모음입니다.

## LangGraph란?

**LangGraph**는 LangChain 팀이 개발한 **상태 기반 워크플로우 프레임워크**입니다. LLM 에이전트와 복잡한 AI 워크플로우를 그래프 형태로 구성하고 실행할 수 있습니다.

### 주요 특징

- 🔄 **상태 관리**: TypedDict를 사용한 강력한 상태 관리
- 🌐 **그래프 기반**: 노드와 엣지로 워크플로우 구성
- 🔀 **조건부 분기**: 동적인 흐름 제어
- 💾 **영속성**: 체크포인트를 통한 상태 저장 및 복원
- 🚀 **스트리밍**: 실시간 결과 전달

## 설치

```bash
pip install langgraph langchain-core
```

## 예제 구성

### 기초 (Beginner)

| 예제 | 설명 |
|------|------|
| [01. Hello World](./beginner/01-hello-world) | 가장 간단한 LangGraph 그래프 |
| [02. Basic State](./beginner/02-basic-state) | 상태 관리 기초 |
| [03. Simple Chain](./beginner/03-simple-chain) | 순차적 노드 연결 |
| [04. Conditional Branching](./beginner/04-conditional-branching) | 조건부 분기 |
| [05. Multiple Nodes](./beginner/05-multiple-nodes) | 복잡한 노드 구성 |

### 중급 (Intermediate)

| 예제 | 설명 |
|------|------|
| [06. Agent with Tools](./intermediate/06-agent-tools) | 도구를 사용하는 에이전트 |
| [07. Human in the Loop](./intermediate/07-human-in-loop) | 인간 개입 패턴 |
| [08. Parallel Execution](./intermediate/08-parallel-execution) | 병렬 실행 |
| [09. Subgraphs](./intermediate/09-subgraphs) | 서브그래프 모듈화 |
| [10. Memory & Persistence](./intermediate/10-memory-persistence) | 메모리와 영속성 |
| [11. Streaming](./intermediate/11-streaming) | 스트리밍 처리 |
| [12. Error Handling](./intermediate/12-error-handling) | 오류 처리 패턴 |

## 소스 코드

모든 예제의 Python 소스 코드는 [guide 폴더](https://github.com/mypalesong/langgraph-ex/tree/main/guide)에서 확인할 수 있습니다.

```bash
# 예제 실행
python guide/beginner/01_hello_world.py
```

## 핵심 개념

### 1. StateGraph

LangGraph의 핵심 클래스입니다. 상태를 관리하는 그래프를 정의합니다.

```python
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    message: str

graph = StateGraph(State)
```

### 2. 노드 (Node)

상태를 변환하는 함수입니다.

```python
def my_node(state: State) -> State:
    return {"message": "Hello!"}

graph.add_node("my_node", my_node)
```

### 3. 엣지 (Edge)

노드 간의 연결을 정의합니다.

```python
graph.add_edge(START, "my_node")
graph.add_edge("my_node", END)
```

### 4. 조건부 엣지

조건에 따라 다른 노드로 분기합니다.

```python
def router(state: State) -> str:
    if state["value"] > 50:
        return "high"
    return "low"

graph.add_conditional_edges("check", router, {"high": "high_node", "low": "low_node"})
```

## 다음 단계

[기초 예제](./beginner/01-hello-world)부터 시작해보세요!
