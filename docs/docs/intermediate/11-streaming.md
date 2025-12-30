---
sidebar_position: 6
---

# 11. Streaming (스트리밍)

실시간으로 결과를 전달하는 스트리밍 패턴입니다.

## 학습 목표

- `stream()` 메서드 사용법
- 다양한 스트리밍 모드
- 노드별 스트리밍 처리
- 이벤트 기반 실시간 처리

## 핵심 개념

### stream() vs invoke()

- `invoke()`: 전체 실행 완료 후 최종 결과 반환
- `stream()`: 각 단계별로 결과를 즉시 반환 (제너레이터)

```python
# invoke: 모든 단계 완료 후 한 번에
result = app.invoke(state)

# stream: 각 단계마다 결과 수신
for event in app.stream(state):
    print(event)  # 실시간 출력
```

## 스트리밍 모드

| 모드 | 설명 |
|------|------|
| `updates` | 각 노드 완료 시 해당 노드의 업데이트만 |
| `values` | 각 단계의 전체 상태 |
| `debug` | 상세 디버그 정보 |
| `messages` | 메시지 스트리밍 (Chat 용) |

## 전체 코드

```python
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
import operator
import time


class StreamState(TypedDict):
    input: str
    steps: Annotated[list[str], operator.add]
    result: str


def step_1(state: StreamState) -> StreamState:
    time.sleep(0.3)  # 작업 시뮬레이션
    return {"steps": ["✓ Step 1: 데이터 로딩 완료"]}


def step_2(state: StreamState) -> StreamState:
    time.sleep(0.3)
    return {"steps": [f"✓ Step 2: 처리 완료 ({state['input'].upper()})"]}


def step_3(state: StreamState) -> StreamState:
    time.sleep(0.3)
    return {"steps": ["✓ Step 3: 분석 완료"]}


def step_4(state: StreamState) -> StreamState:
    time.sleep(0.3)
    return {
        "steps": ["✓ Step 4: 결과 생성"],
        "result": f"[완료] {state['input']} 처리됨"
    }


def create_streaming_graph():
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
```

## Updates 모드

각 노드 완료 시 해당 노드의 출력만 반환합니다.

```python
app = create_streaming_graph()

for event in app.stream(
    {"input": "Hello", "steps": [], "result": ""},
    stream_mode="updates"
):
    for node_name, output in event.items():
        print(f"[{node_name}] {output.get('steps', [])}")
```

출력:
```
[0.3s] [step_1] ['✓ Step 1: 데이터 로딩 완료']
[0.6s] [step_2] ['✓ Step 2: 처리 완료 (HELLO)']
[0.9s] [step_3] ['✓ Step 3: 분석 완료']
[1.2s] [step_4] ['✓ Step 4: 결과 생성']
```

## Values 모드

각 단계 후 전체 상태를 반환합니다.

```python
for state in app.stream(initial_state, stream_mode="values"):
    print(f"steps: {state.get('steps', [])}")
    print(f"result: {state.get('result', '')}")
    print("---")
```

## Debug 모드

상세한 실행 정보를 반환합니다.

```python
for event in app.stream(initial_state, stream_mode="debug"):
    if event.get("type") == "task":
        print(f"[Task] 노드 '{event['payload']['name']}' 실행 중")
    elif event.get("type") == "task_result":
        print(f"[Result] 완료")
```

## 실시간 토큰 스트리밍

LLM 응답을 토큰 단위로 스트리밍합니다.

```python
# LLM과 함께 사용 시
for event in app.stream(state, stream_mode="messages"):
    for message_chunk in event:
        if hasattr(message_chunk, "content"):
            print(message_chunk.content, end="", flush=True)
```

## 비동기 스트리밍

```python
async def stream_async():
    async for event in app.astream(state, stream_mode="updates"):
        print(event)
```

## 활용 예시

### 진행률 표시

```python
total_steps = 4
completed = 0

for event in app.stream(state, stream_mode="updates"):
    completed += 1
    progress = (completed / total_steps) * 100
    print(f"진행률: {progress:.0f}%")
```

### 웹 서버 통합

```python
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

app = FastAPI()

@app.post("/process")
async def process(input_data: str):
    async def generate():
        async for event in graph.astream({"input": input_data}):
            yield f"data: {event}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
```

## 스트리밍 모드 비교

```
invoke():      |-------- 전체 실행 --------|→ 결과

stream(updates):
  step_1: |-----|→ 출력
  step_2:       |-----|→ 출력
  step_3:             |-----|→ 출력
  step_4:                   |-----|→ 출력
```

## 다음 단계

[12. Error Handling](./12-error-handling)에서 오류 처리 패턴을 배웁니다.
