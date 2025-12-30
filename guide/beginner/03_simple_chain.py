"""
LangGraph 예제 03: Simple Chain (순차적 노드 연결)
여러 노드를 순차적으로 연결하는 체인 패턴

이 예제에서 배우는 것:
- 여러 노드의 순차적 연결
- 데이터 파이프라인 구성
- 노드 간 데이터 전달
"""

from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
import operator


class ChainState(TypedDict):
    # 각 단계의 처리 결과를 누적
    text: str
    steps: Annotated[list[str], operator.add]


# 1단계: 텍스트 정규화
def normalize_text(state: ChainState) -> ChainState:
    """텍스트를 소문자로 변환하고 공백 정리"""
    text = state["text"].lower().strip()
    return {
        "text": text,
        "steps": ["1. 텍스트 정규화 완료"],
    }


# 2단계: 특수문자 제거
def remove_special_chars(state: ChainState) -> ChainState:
    """특수문자 제거"""
    import re

    text = re.sub(r"[^\w\s]", "", state["text"])
    return {
        "text": text,
        "steps": ["2. 특수문자 제거 완료"],
    }


# 3단계: 단어 토큰화
def tokenize(state: ChainState) -> ChainState:
    """공백 기준 토큰화"""
    words = state["text"].split()
    text = " | ".join(words)
    return {
        "text": text,
        "steps": [f"3. 토큰화 완료 ({len(words)}개 단어)"],
    }


# 4단계: 결과 포맷팅
def format_result(state: ChainState) -> ChainState:
    """최종 결과 포맷팅"""
    formatted = f"[처리됨] {state['text']}"
    return {
        "text": formatted,
        "steps": ["4. 포맷팅 완료"],
    }


def create_chain_graph():
    """순차적 체인 그래프 생성"""
    graph = StateGraph(ChainState)

    # 노드 추가
    graph.add_node("normalize", normalize_text)
    graph.add_node("remove_special", remove_special_chars)
    graph.add_node("tokenize", tokenize)
    graph.add_node("format", format_result)

    # 순차적 엣지 연결
    graph.add_edge(START, "normalize")
    graph.add_edge("normalize", "remove_special")
    graph.add_edge("remove_special", "tokenize")
    graph.add_edge("tokenize", "format")
    graph.add_edge("format", END)

    return graph.compile()


if __name__ == "__main__":
    print("=== Simple Chain 예제 ===")

    app = create_chain_graph()

    # 테스트 입력
    input_text = "  Hello, WORLD! This is a TEST...  "

    print(f"입력: '{input_text}'")
    print("-" * 50)

    # 그래프 실행
    result = app.invoke({"text": input_text, "steps": []})

    print("처리 단계:")
    for step in result["steps"]:
        print(f"  {step}")

    print("-" * 50)
    print(f"최종 결과: '{result['text']}'")

    # 그래프 구조 출력
    print("\n=== 그래프 구조 (Mermaid) ===")
    print(app.get_graph().draw_mermaid())
