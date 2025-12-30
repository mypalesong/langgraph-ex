"""
LangGraph 예제 06: Agent with Tools (도구를 사용하는 에이전트)
LLM 에이전트가 도구를 사용하여 작업을 수행하는 패턴

이 예제에서 배우는 것:
- ToolNode 사용법
- 도구 정의 및 바인딩
- 에이전트 루프 구현
- 도구 호출 결과 처리
"""

from typing import TypedDict, Annotated, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, BaseMessage
from langchain_core.tools import tool


# === 도구 정의 ===
@tool
def calculator(expression: str) -> str:
    """수학 계산을 수행합니다. 예: '2 + 3 * 4'"""
    try:
        # 주의: 실제 프로덕션에서는 안전한 평가기 사용 권장
        result = eval(expression)
        return f"계산 결과: {expression} = {result}"
    except Exception as e:
        return f"계산 오류: {e}"


@tool
def weather(city: str) -> str:
    """도시의 현재 날씨를 조회합니다."""
    # 시뮬레이션된 날씨 데이터
    weather_data = {
        "서울": "맑음, 15°C",
        "부산": "흐림, 18°C",
        "제주": "비, 20°C",
    }
    return weather_data.get(city, f"{city}의 날씨 정보가 없습니다.")


@tool
def search(query: str) -> str:
    """정보를 검색합니다."""
    # 시뮬레이션된 검색 결과
    results = {
        "python": "Python은 범용 프로그래밍 언어입니다.",
        "langgraph": "LangGraph는 LLM 워크플로우 프레임워크입니다.",
    }
    for key, value in results.items():
        if key in query.lower():
            return value
    return f"'{query}'에 대한 검색 결과가 없습니다."


# 도구 리스트
tools = [calculator, weather, search]


# === 상태 정의 ===
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


# === 간단한 Mock Agent (LLM 없이 시뮬레이션) ===
class MockAgent:
    """
    실제 LLM 대신 사용하는 Mock 에이전트
    실제 구현에서는 ChatOpenAI, ChatAnthropic 등 사용
    """

    def __init__(self, tools):
        self.tools = {t.name: t for t in tools}
        self.call_count = 0

    def invoke(self, messages: list) -> AIMessage:
        """메시지를 처리하고 응답 생성"""
        last_message = messages[-1]
        content = last_message.content if hasattr(last_message, "content") else str(last_message)

        self.call_count += 1

        # 간단한 의도 파악 및 도구 호출 시뮬레이션
        if self.call_count == 1:
            if "날씨" in content or "weather" in content.lower():
                # 도구 호출 결정
                return AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "id": "call_1",
                            "name": "weather",
                            "args": {"city": "서울"},
                        }
                    ],
                )
            elif "계산" in content or any(op in content for op in ["+", "-", "*", "/"]):
                return AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "id": "call_1",
                            "name": "calculator",
                            "args": {"expression": "2 + 3 * 4"},
                        }
                    ],
                )
            elif "검색" in content or "search" in content.lower():
                return AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "id": "call_1",
                            "name": "search",
                            "args": {"query": "langgraph"},
                        }
                    ],
                )

        # 도구 결과를 받은 후 최종 응답
        tool_results = [m for m in messages if isinstance(m, ToolMessage)]
        if tool_results:
            result = tool_results[-1].content
            return AIMessage(content=f"요청하신 정보입니다: {result}")

        return AIMessage(content="무엇을 도와드릴까요?")


# 에이전트 인스턴스
agent = MockAgent(tools)


# === 노드 함수 ===
def call_agent(state: AgentState) -> AgentState:
    """에이전트 호출"""
    messages = state["messages"]
    response = agent.invoke(messages)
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

    # 에이전트 -> 조건부 분기 (도구 호출 or 종료)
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


if __name__ == "__main__":
    print("=== Agent with Tools 예제 ===\n")

    app = create_agent_graph()

    # 테스트 1: 날씨 조회
    print("--- 테스트 1: 날씨 조회 ---")
    agent.call_count = 0
    result = app.invoke({"messages": [HumanMessage(content="서울 날씨 알려줘")]})
    for msg in result["messages"]:
        role = "User" if isinstance(msg, HumanMessage) else "Agent"
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            print(f"[{role}] 도구 호출: {msg.tool_calls[0]['name']}")
        elif isinstance(msg, ToolMessage):
            print(f"[Tool] {msg.content}")
        else:
            print(f"[{role}] {msg.content}")
    print()

    # 테스트 2: 계산
    print("--- 테스트 2: 계산 ---")
    agent.call_count = 0
    result = app.invoke({"messages": [HumanMessage(content="2 + 3 * 4 계산해줘")]})
    for msg in result["messages"]:
        role = "User" if isinstance(msg, HumanMessage) else "Agent"
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            print(f"[{role}] 도구 호출: {msg.tool_calls[0]['name']}")
        elif isinstance(msg, ToolMessage):
            print(f"[Tool] {msg.content}")
        else:
            print(f"[{role}] {msg.content}")
    print()

    # 테스트 3: 검색
    print("--- 테스트 3: 검색 ---")
    agent.call_count = 0
    result = app.invoke({"messages": [HumanMessage(content="langgraph 검색해줘")]})
    for msg in result["messages"]:
        role = "User" if isinstance(msg, HumanMessage) else "Agent"
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            print(f"[{role}] 도구 호출: {msg.tool_calls[0]['name']}")
        elif isinstance(msg, ToolMessage):
            print(f"[Tool] {msg.content}")
        else:
            print(f"[{role}] {msg.content}")

    # 그래프 구조
    print("\n=== 그래프 구조 (Mermaid) ===")
    print(app.get_graph().draw_mermaid())
