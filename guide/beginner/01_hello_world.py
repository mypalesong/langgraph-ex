"""
LangGraph 예제 01: Hello World
가장 간단한 LangGraph 그래프 예제

이 예제에서 배우는 것:
- StateGraph 생성
- 노드 추가
- 엣지 연결
- 그래프 컴파일 및 실행
"""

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

    # 그래프 구조 시각화 (Mermaid 형식)
    print("\n=== 그래프 구조 ===")
    print(app.get_graph().draw_mermaid())
