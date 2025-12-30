"""
LangGraph 예제 11: Streaming (스트리밍)
실시간으로 결과를 전달하는 스트리밍 패턴

이 예제에서 배우는 것:
- stream() 메서드 사용법
- 다양한 스트리밍 모드 (values, updates, debug)
- 노드별 스트리밍 처리
- 이벤트 기반 실시간 처리
"""

from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
import operator
import time


class StreamState(TypedDict):
    input: str
    steps: Annotated[list[str], operator.add]
    result: str


# === 시뮬레이션 노드들 (각 단계에서 지연 발생) ===
def step_1(state: StreamState) -> StreamState:
    """1단계: 데이터 로딩"""
    time.sleep(0.3)  # 작업 시뮬레이션
    return {
        "steps": ["✓ Step 1: 데이터 로딩 완료"],
    }


def step_2(state: StreamState) -> StreamState:
    """2단계: 데이터 처리"""
    time.sleep(0.3)
    processed = state["input"].upper()
    return {
        "steps": [f"✓ Step 2: 데이터 처리 완료 ({processed})"],
    }


def step_3(state: StreamState) -> StreamState:
    """3단계: 분석"""
    time.sleep(0.3)
    word_count = len(state["input"].split())
    return {
        "steps": [f"✓ Step 3: 분석 완료 ({word_count}개 단어)"],
    }


def step_4(state: StreamState) -> StreamState:
    """4단계: 결과 생성"""
    time.sleep(0.3)
    result = f"[완료] 입력 '{state['input']}' 처리됨"
    return {
        "steps": ["✓ Step 4: 결과 생성 완료"],
        "result": result,
    }


def create_streaming_graph():
    """스트리밍 그래프 생성"""
    graph = StateGraph(StreamState)

    graph.add_node("step_1", step_1)
    graph.add_node("step_2", step_2)
    graph.add_node("step_3", step_3)
    graph.add_node("step_4", step_4)

    graph.add_edge(START, "step_1")
    graph.add_edge("step_1", "step_2")
    graph.add_edge("step_2", "step_3")
    graph.add_edge("step_3", "step_4")
    graph.add_edge("step_4", END)

    return graph.compile()


# === 토큰 스트리밍 시뮬레이션 ===
class TokenState(TypedDict):
    prompt: str
    tokens: Annotated[list[str], operator.add]
    response: str


def generate_tokens(state: TokenState) -> TokenState:
    """토큰 단위 생성 시뮬레이션"""
    prompt = state["prompt"]
    # 실제로는 LLM에서 토큰이 생성됨
    response_words = f"안녕하세요! '{prompt}'에 대한 답변입니다. LangGraph는 강력한 워크플로우 프레임워크입니다.".split()

    tokens = []
    for word in response_words:
        time.sleep(0.1)  # 토큰 생성 지연 시뮬레이션
        tokens.append(word + " ")

    return {
        "tokens": tokens,
        "response": " ".join(response_words),
    }


def create_token_graph():
    """토큰 스트리밍 그래프"""
    graph = StateGraph(TokenState)

    graph.add_node("generate", generate_tokens)
    graph.add_edge(START, "generate")
    graph.add_edge("generate", END)

    return graph.compile()


if __name__ == "__main__":
    print("=== Streaming 예제 ===\n")

    # === 테스트 1: 기본 스트리밍 (updates 모드) ===
    print("--- 테스트 1: Updates 모드 스트리밍 ---")
    app = create_streaming_graph()

    print("입력: 'Hello LangGraph World'")
    print("실시간 진행 상황:")

    start_time = time.time()
    for event in app.stream(
        {"input": "Hello LangGraph World", "steps": [], "result": ""},
        stream_mode="updates",
    ):
        elapsed = time.time() - start_time
        for node_name, node_output in event.items():
            if "steps" in node_output:
                for step in node_output["steps"]:
                    print(f"  [{elapsed:.1f}s] {step}")
            if "result" in node_output and node_output["result"]:
                print(f"  [{elapsed:.1f}s] 결과: {node_output['result']}")

    print()

    # === 테스트 2: Values 모드 스트리밍 ===
    print("--- 테스트 2: Values 모드 스트리밍 ---")
    print("입력: 'Test Stream'")
    print("각 단계 후 전체 상태:")

    step_num = 0
    for state in app.stream(
        {"input": "Test Stream", "steps": [], "result": ""},
        stream_mode="values",
    ):
        step_num += 1
        print(f"  [State {step_num}]")
        print(f"    steps: {state.get('steps', [])[-1:] if state.get('steps') else []}")
        if state.get("result"):
            print(f"    result: {state['result']}")

    print()

    # === 테스트 3: Debug 모드 (상세 정보) ===
    print("--- 테스트 3: Debug 모드 스트리밍 ---")
    print("입력: 'Debug Test'")
    print("상세 이벤트:")

    for event in app.stream(
        {"input": "Debug Test", "steps": [], "result": ""},
        stream_mode="debug",
    ):
        event_type = event.get("type", "unknown")
        if event_type == "task":
            print(f"  [Task] 노드 '{event.get('payload', {}).get('name', 'N/A')}' 실행")
        elif event_type == "task_result":
            print(f"  [Result] 완료")

    print()

    # === 테스트 4: 토큰 스트리밍 시뮬레이션 ===
    print("--- 테스트 4: 토큰 스트리밍 시뮬레이션 ---")
    token_app = create_token_graph()

    print("프롬프트: 'LangGraph란?'")
    print("응답 (토큰 단위):", end=" ", flush=True)

    for event in token_app.stream(
        {"prompt": "LangGraph란?", "tokens": [], "response": ""},
        stream_mode="updates",
    ):
        if "generate" in event:
            tokens = event["generate"].get("tokens", [])
            for token in tokens:
                print(token, end="", flush=True)
                time.sleep(0.05)  # 출력 지연

    print("\n")

    # === 테스트 5: 병렬 노드 스트리밍 ===
    print("--- 테스트 5: 동시 처리 스트리밍 정보 ---")
    print("Tips:")
    print("  - stream_mode='updates': 각 노드 완료 시 업데이트만")
    print("  - stream_mode='values': 각 단계의 전체 상태")
    print("  - stream_mode='debug': 상세 디버그 정보")
    print("  - stream_mode='messages': 메시지 스트리밍 (Chat용)")

    # 그래프 구조
    print("\n=== 그래프 구조 (Mermaid) ===")
    print(app.get_graph().draw_mermaid())
