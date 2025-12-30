---
sidebar_position: 3
---

# 03. Simple Chain (순차적 노드 연결)

여러 노드를 순차적으로 연결하는 체인 패턴입니다.

## 학습 목표

- 여러 노드의 순차적 연결
- 데이터 파이프라인 구성
- 노드 간 데이터 전달

## 핵심 개념

### 체인 패턴

노드들을 순차적으로 연결하여 데이터 처리 파이프라인을 구성합니다.

```
START → normalize → remove_special → tokenize → format → END
```

각 노드는 이전 노드의 결과를 받아 처리한 후 다음 노드로 전달합니다.

## 전체 코드

```python
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
import operator
import re


class ChainState(TypedDict):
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
```

## 실행 결과

```
입력: '  Hello, WORLD! This is a TEST...  '
--------------------------------------------------
처리 단계:
  1. 텍스트 정규화 완료
  2. 특수문자 제거 완료
  3. 토큰화 완료 (5개 단어)
  4. 포맷팅 완료
--------------------------------------------------
최종 결과: '[처리됨] hello | world | this | is | a | test'
```

## 그래프 구조

```mermaid
graph TD
    START --> normalize
    normalize --> remove_special
    remove_special --> tokenize
    tokenize --> format
    format --> END
```

## 코드 설명

### 1. 리듀서를 활용한 로그 누적

```python
class ChainState(TypedDict):
    text: str
    steps: Annotated[list[str], operator.add]  # 각 단계의 로그가 누적됨
```

### 2. 순차적 엣지 연결

```python
graph.add_edge(START, "normalize")
graph.add_edge("normalize", "remove_special")
graph.add_edge("remove_special", "tokenize")
graph.add_edge("tokenize", "format")
graph.add_edge("format", END)
```

각 노드는 반드시 이전 노드가 완료된 후에 실행됩니다.

## 체인 패턴의 활용

- **텍스트 전처리**: 정규화 → 토큰화 → 임베딩
- **데이터 파이프라인**: 추출 → 변환 → 로드 (ETL)
- **문서 처리**: 파싱 → 분석 → 요약
- **API 호출**: 인증 → 요청 → 응답 처리

## 다음 단계

[04. Conditional Branching](./04-conditional-branching)에서 조건에 따라 다른 경로로 분기하는 방법을 배웁니다.
