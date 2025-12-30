---
sidebar_position: 1
---

# 06. Agent with Tools (도구를 사용하는 에이전트)

LLM 에이전트가 도구를 사용하여 작업을 수행하는 패턴입니다.

## 학습 목표

- ToolNode 사용법
- 도구 정의 및 바인딩
- 에이전트 루프 구현
- 도구 호출 결과 처리

## 핵심 개념

### 에이전트 루프

에이전트는 다음 사이클을 반복합니다:

```
에이전트 → 도구 필요? → Yes → 도구 실행 → 결과로 다시 에이전트
                    → No → 최종 응답 → END
```

### ToolNode

LangGraph에서 제공하는 도구 실행 노드입니다.

```python
from langgraph.prebuilt import ToolNode

tool_node = ToolNode(tools)
```

## 전체 코드

```python
from typing import TypedDict, Annotated, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain_core.tools import tool


# === 도구 정의 ===
@tool
def calculator(expression: str) -> str:
    """수학 계산을 수행합니다. 예: '2 + 3 * 4'"""
    try:
        result = eval(expression)
        return f"계산 결과: {expression} = {result}"
    except Exception as e:
        return f"계산 오류: {e}"


@tool
def weather(city: str) -> str:
    """도시의 현재 날씨를 조회합니다."""
    weather_data = {
        "서울": "맑음, 15°C",
        "부산": "흐림, 18°C",
        "제주": "비, 20°C",
    }
    return weather_data.get(city, f"{city}의 날씨 정보가 없습니다.")


@tool
def search(query: str) -> str:
    """정보를 검색합니다."""
    results = {
        "python": "Python은 범용 프로그래밍 언어입니다.",
        "langgraph": "LangGraph는 LLM 워크플로우 프레임워크입니다.",
    }
    for key, value in results.items():
        if key in query.lower():
            return value
    return f"'{query}'에 대한 검색 결과가 없습니다."


tools = [calculator, weather, search]


# === 상태 정의 ===
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


# === 노드 함수 ===
def call_agent(state: AgentState) -> AgentState:
    """에이전트(LLM) 호출"""
    # 실제로는 LLM을 호출하여 도구 사용 여부 결정
    # 여기서는 시뮬레이션
    messages = state["messages"]
    last_message = messages[-1]

    # LLM이 도구 호출을 결정한 경우
    if "날씨" in last_message.content:
        response = AIMessage(
            content="",
            tool_calls=[{
                "id": "call_1",
                "name": "weather",
                "args": {"city": "서울"},
            }]
        )
    else:
        response = AIMessage(content="무엇을 도와드릴까요?")

    return {"messages": [response]}


def should_continue(state: AgentState) -> Literal["tools", "end"]:
    """다음 단계 결정: 도구 호출 or 종료"""
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return "end"


def create_agent_graph():
    graph = StateGraph(AgentState)

    # 노드 추가
    graph.add_node("agent", call_agent)
    graph.add_node("tools", ToolNode(tools))

    # 엣지 구성
    graph.add_edge(START, "agent")

    # 에이전트 → 조건부 분기
    graph.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "end": END,
        },
    )

    # 도구 실행 후 다시 에이전트로
    graph.add_edge("tools", "agent")

    return graph.compile()
```

## 실행 결과

```
--- 날씨 조회 ---
[User] 서울 날씨 알려줘
[Agent] 도구 호출: weather
[Tool] 맑음, 15°C
[Agent] 요청하신 정보입니다: 맑음, 15°C
```

## 그래프 구조

```mermaid
graph TD
    START --> agent
    agent -->|도구 필요| tools
    agent -->|완료| END
    tools --> agent
```

## 실제 LLM과 연동하기

```python
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4")
llm_with_tools = llm.bind_tools(tools)

def call_agent(state: AgentState) -> AgentState:
    response = llm_with_tools.invoke(state["messages"])
    return {"messages": [response]}
```

## 도구 정의 팁

### @tool 데코레이터

```python
@tool
def my_tool(param: str) -> str:
    """도구 설명 (LLM이 이 설명을 보고 도구 사용을 결정)"""
    return result
```

### Pydantic 스키마

```python
from pydantic import BaseModel, Field

class SearchInput(BaseModel):
    query: str = Field(description="검색할 쿼리")
    max_results: int = Field(default=5, description="최대 결과 수")

@tool(args_schema=SearchInput)
def advanced_search(query: str, max_results: int) -> str:
    ...
```

## 다음 단계

[07. Human in the Loop](./07-human-in-loop)에서 인간 개입 패턴을 배웁니다.
