---
sidebar_position: 5
---

# 10. Memory & Persistence (메모리와 영속성)

대화 기록과 상태를 저장하고 복원하는 패턴입니다.

## 학습 목표

- MemorySaver를 사용한 인메모리 체크포인팅
- thread_id를 통한 세션 관리
- 상태 조회 및 업데이트
- 대화 히스토리 관리

## 핵심 개념

### 체크포인터 (Checkpointer)

그래프 실행 중 상태를 저장합니다.

```python
from langgraph.checkpoint.memory import MemorySaver

checkpointer = MemorySaver()
app = graph.compile(checkpointer=checkpointer)
```

### thread_id

각 세션(대화)을 구분하는 식별자입니다.

```python
config = {"configurable": {"thread_id": "user-session-1"}}
result = app.invoke(state, config)
```

## 대화형 메모리 예제

```python
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage


class ConversationState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    context: dict


def chatbot(state: ConversationState) -> ConversationState:
    """컨텍스트를 기억하는 챗봇"""
    messages = state["messages"]
    context = state.get("context", {})
    last_message = messages[-1].content

    # 이름 저장
    if "저장" in last_message and "이름" in last_message:
        name = last_message.split()[-1]
        return {
            "messages": [AIMessage(content=f"이름 '{name}'을 저장했습니다.")],
            "context": {"user_name": name},
        }

    # 이름 조회
    if "이름" in last_message:
        name = context.get("user_name", "알 수 없음")
        return {
            "messages": [AIMessage(content=f"당신의 이름은 '{name}'입니다.")],
        }

    return {"messages": [AIMessage(content=f"말씀: '{last_message}'")]}


def create_conversation_graph():
    graph = StateGraph(ConversationState)
    graph.add_node("chatbot", chatbot)
    graph.add_edge(START, "chatbot")
    graph.add_edge("chatbot", END)

    checkpointer = MemorySaver()
    return graph.compile(checkpointer=checkpointer)
```

## 사용 예시

```python
app = create_conversation_graph()

# 세션 설정
config = {"configurable": {"thread_id": "user-1"}}

# 대화 1: 이름 저장
result = app.invoke({
    "messages": [HumanMessage(content="내 이름 저장 홍길동")],
    "context": {}
}, config)
print(result["messages"][-1].content)
# "이름 '홍길동'을 저장했습니다."

# 대화 2: 이름 확인 (이전 컨텍스트 기억!)
result = app.invoke({
    "messages": [HumanMessage(content="내 이름이 뭐야?")]
}, config)
print(result["messages"][-1].content)
# "당신의 이름은 '홍길동'입니다."
```

## 상태 조회 및 업데이트

```python
# 현재 상태 조회
state = app.get_state(config)
print(state.values["context"])  # {'user_name': '홍길동'}
print(len(state.values["messages"]))  # 메시지 수

# 상태 직접 업데이트
app.update_state(config, {"context": {"user_name": "새이름"}})

# 상태 히스토리 조회
for h in app.get_state_history(config):
    print(h.config["configurable"]["checkpoint_id"])
```

## 세션 격리

다른 thread_id는 완전히 분리된 상태를 가집니다.

```python
config1 = {"configurable": {"thread_id": "user-1"}}
config2 = {"configurable": {"thread_id": "user-2"}}

# user-1: 이름 저장
app.invoke({"messages": [HumanMessage("이름 저장 홍길동")]}, config1)

# user-2: 이름 조회 (user-1과 무관)
result = app.invoke({"messages": [HumanMessage("내 이름?")]}, config2)
# "당신의 이름은 '알 수 없음'입니다."  # 다른 세션이므로 모름
```

## 영속성 옵션

| 체크포인터 | 저장 위치 | 용도 |
|-----------|----------|------|
| `MemorySaver` | 메모리 | 개발/테스트 |
| `SqliteSaver` | SQLite | 로컬 영속성 |
| `PostgresSaver` | PostgreSQL | 프로덕션 |

### SQLite 사용 예시

```python
from langgraph.checkpoint.sqlite import SqliteSaver

with SqliteSaver.from_conn_string("checkpoints.db") as checkpointer:
    app = graph.compile(checkpointer=checkpointer)
    # 앱 재시작 후에도 상태 유지
```

## 주요 메서드

| 메서드 | 설명 |
|--------|------|
| `get_state(config)` | 현재 상태 조회 |
| `update_state(config, values)` | 상태 업데이트 |
| `get_state_history(config)` | 상태 히스토리 (time travel) |

## 활용 사례

- **챗봇**: 대화 히스토리 유지
- **워크플로우**: 중단된 작업 재개
- **디버깅**: 과거 상태로 롤백
- **감사**: 상태 변경 이력 추적

## 다음 단계

[11. Streaming](./11-streaming)에서 실시간 스트리밍 처리를 배웁니다.
