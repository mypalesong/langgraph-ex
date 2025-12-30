"""
LangGraph 예제 10: Memory & Persistence (메모리와 영속성)
대화 기록과 상태를 저장하고 복원하는 패턴

이 예제에서 배우는 것:
- MemorySaver를 사용한 인메모리 체크포인팅
- thread_id를 통한 세션 관리
- 상태 조회 및 업데이트
- 대화 히스토리 관리
"""

from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
import operator


# === 대화형 메모리 예제 ===
class ConversationState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    context: dict


def chatbot(state: ConversationState) -> ConversationState:
    """간단한 챗봇 (에코 + 컨텍스트 기반)"""
    messages = state["messages"]
    context = state.get("context", {})

    last_message = messages[-1].content if messages else ""

    # 컨텍스트 기반 응답
    if "이름" in last_message and "저장" not in last_message:
        name = context.get("user_name", "알 수 없음")
        response = f"당신의 이름은 '{name}'입니다."
    elif "저장" in last_message and "이름" in last_message:
        # 이름 저장 시도
        parts = last_message.split()
        for i, p in enumerate(parts):
            if "이름" in p and i + 1 < len(parts):
                name = parts[-1]
                return {
                    "messages": [AIMessage(content=f"이름 '{name}'을(를) 저장했습니다.")],
                    "context": {"user_name": name},
                }
        response = "이름을 인식하지 못했습니다. '내 이름 저장 홍길동' 형식으로 말씀해주세요."
    elif "기억" in last_message:
        if context:
            items = [f"{k}: {v}" for k, v in context.items()]
            response = f"저장된 정보: {', '.join(items)}"
        else:
            response = "저장된 정보가 없습니다."
    else:
        response = f"말씀하신 내용: '{last_message}'"

    return {"messages": [AIMessage(content=response)]}


def create_conversation_graph():
    """대화형 그래프 생성"""
    graph = StateGraph(ConversationState)

    graph.add_node("chatbot", chatbot)
    graph.add_edge(START, "chatbot")
    graph.add_edge("chatbot", END)

    # 메모리 체크포인터 추가
    checkpointer = MemorySaver()

    return graph.compile(checkpointer=checkpointer)


# === 카운터 메모리 예제 ===
class CounterState(TypedDict):
    count: int
    history: Annotated[list[str], operator.add]


def increment(state: CounterState) -> CounterState:
    """카운트 증가"""
    new_count = state["count"] + 1
    return {
        "count": new_count,
        "history": [f"증가: {state['count']} → {new_count}"],
    }


def decrement(state: CounterState) -> CounterState:
    """카운트 감소"""
    new_count = state["count"] - 1
    return {
        "count": new_count,
        "history": [f"감소: {state['count']} → {new_count}"],
    }


def create_counter_graph(operation: str):
    """카운터 그래프 생성"""
    graph = StateGraph(CounterState)

    if operation == "increment":
        graph.add_node("operation", increment)
    else:
        graph.add_node("operation", decrement)

    graph.add_edge(START, "operation")
    graph.add_edge("operation", END)

    checkpointer = MemorySaver()
    return graph.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    print("=== Memory & Persistence 예제 ===\n")

    # === 테스트 1: 대화형 메모리 ===
    print("--- 테스트 1: 대화형 메모리 ---")
    conv_app = create_conversation_graph()

    # 세션 설정
    thread_id = "user-session-1"
    config = {"configurable": {"thread_id": thread_id}}

    # 대화 1: 이름 저장
    print("[대화 1] 이름 저장")
    result = conv_app.invoke(
        {"messages": [HumanMessage(content="내 이름 저장 홍길동")], "context": {}},
        config,
    )
    print(f"  User: 내 이름 저장 홍길동")
    print(f"  Bot: {result['messages'][-1].content}")

    # 대화 2: 이름 확인 (이전 컨텍스트 기억)
    print("\n[대화 2] 이름 확인")
    result = conv_app.invoke(
        {"messages": [HumanMessage(content="내 이름이 뭐야?")]},
        config,
    )
    print(f"  User: 내 이름이 뭐야?")
    print(f"  Bot: {result['messages'][-1].content}")

    # 대화 3: 기억 확인
    print("\n[대화 3] 저장된 정보 확인")
    result = conv_app.invoke(
        {"messages": [HumanMessage(content="뭘 기억하고 있어?")]},
        config,
    )
    print(f"  User: 뭘 기억하고 있어?")
    print(f"  Bot: {result['messages'][-1].content}")

    # 상태 조회
    print("\n[상태 조회]")
    state = conv_app.get_state(config)
    print(f"  저장된 컨텍스트: {state.values.get('context', {})}")
    print(f"  메시지 수: {len(state.values.get('messages', []))}")

    # === 테스트 2: 다른 세션 ===
    print("\n--- 테스트 2: 다른 세션 (격리됨) ---")
    config2 = {"configurable": {"thread_id": "user-session-2"}}

    result = conv_app.invoke(
        {"messages": [HumanMessage(content="내 이름이 뭐야?")], "context": {}},
        config2,
    )
    print(f"  User (새 세션): 내 이름이 뭐야?")
    print(f"  Bot: {result['messages'][-1].content}")

    # === 테스트 3: 상태 직접 업데이트 ===
    print("\n--- 테스트 3: 상태 직접 업데이트 ---")
    inc_app = create_counter_graph("increment")
    dec_app = create_counter_graph("decrement")

    counter_config = {"configurable": {"thread_id": "counter-1"}}

    # 초기화
    result = inc_app.invoke({"count": 0, "history": []}, counter_config)
    print(f"  증가 1: count = {result['count']}")

    result = inc_app.invoke({"count": result["count"], "history": result["history"]}, counter_config)
    print(f"  증가 2: count = {result['count']}")

    result = inc_app.invoke({"count": result["count"], "history": result["history"]}, counter_config)
    print(f"  증가 3: count = {result['count']}")

    # 히스토리 확인
    print(f"\n  히스토리: {result['history']}")

    # 상태 직접 업데이트
    print("\n[상태 직접 업데이트: count를 100으로 설정]")
    inc_app.update_state(counter_config, {"count": 100})

    # 업데이트된 상태 확인
    state = inc_app.get_state(counter_config)
    print(f"  업데이트 후 count: {state.values['count']}")

    # === 테스트 4: 상태 히스토리 조회 ===
    print("\n--- 테스트 4: 상태 히스토리 ---")
    history = list(inc_app.get_state_history(counter_config))
    print(f"  저장된 상태 수: {len(history)}")
    for i, h in enumerate(history[:3]):  # 최근 3개만 표시
        print(f"    [{i}] count={h.values.get('count')}, checkpoint={h.config['configurable'].get('checkpoint_id', 'N/A')[:8]}...")

    # 그래프 구조
    print("\n=== 대화형 그래프 구조 (Mermaid) ===")
    print(conv_app.get_graph().draw_mermaid())
