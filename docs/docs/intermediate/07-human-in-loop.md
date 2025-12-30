---
sidebar_position: 2
---

# 07. Human in the Loop (인간 개입)

실행 중 사람의 승인이나 입력을 받는 패턴입니다.

## 학습 목표

- interrupt_before/after 사용법
- 체크포인트를 통한 실행 중단 및 재개
- 사람의 승인 프로세스 구현

## 핵심 개념

### Interrupt

그래프 실행을 특정 지점에서 중단하고 외부 입력을 기다릴 수 있습니다.

```python
graph.compile(
    checkpointer=MemorySaver(),
    interrupt_before=["approval_node"],  # 노드 실행 전 중단
    interrupt_after=["request_node"],    # 노드 실행 후 중단
)
```

### 체크포인터

상태를 저장하고 복원하여 중단된 지점에서 재개할 수 있습니다.

```python
from langgraph.checkpoint.memory import MemorySaver

checkpointer = MemorySaver()
```

## 전체 코드

```python
from typing import TypedDict, Annotated, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
import operator


class ApprovalState(TypedDict):
    task: str
    amount: float
    status: str
    approver: str
    logs: Annotated[list[str], operator.add]


def submit_request(state: ApprovalState) -> ApprovalState:
    """요청 제출"""
    return {
        "status": "PENDING",
        "logs": [f"📝 요청 제출: {state['task']} ({state['amount']:,}원)"],
    }


def check_auto_approval(state: ApprovalState) -> Literal["auto", "manual"]:
    """자동 승인 여부 확인 (100만원 미만은 자동)"""
    if state["amount"] < 1_000_000:
        return "auto"
    return "manual"


def auto_approve(state: ApprovalState) -> ApprovalState:
    """자동 승인 처리"""
    return {
        "status": "AUTO_APPROVED",
        "approver": "SYSTEM",
        "logs": ["✅ 자동 승인됨 (100만원 미만)"],
    }


def wait_for_approval(state: ApprovalState) -> ApprovalState:
    """수동 승인 대기 (여기서 interrupt 발생)"""
    return {
        "status": "WAITING_APPROVAL",
        "logs": ["⏳ 관리자 승인 대기 중..."],
    }


def process_approval(state: ApprovalState) -> ApprovalState:
    """승인 결과 처리"""
    if state["status"] == "APPROVED":
        return {"logs": [f"✅ 승인 완료 (승인자: {state['approver']})"]}
    elif state["status"] == "REJECTED":
        return {"logs": [f"❌ 거부됨 (처리자: {state['approver']})"]}
    return {"logs": ["⚠️ 알 수 없는 상태"]}


def execute_task(state: ApprovalState) -> ApprovalState:
    """작업 실행"""
    if "APPROVED" in state["status"]:
        return {
            "status": "COMPLETED",
            "logs": [f"🚀 작업 실행 완료: {state['task']}"],
        }
    return {
        "status": "CANCELLED",
        "logs": ["🛑 작업 취소됨"],
    }


def create_approval_graph():
    graph = StateGraph(ApprovalState)

    graph.add_node("submit", submit_request)
    graph.add_node("auto_approve", auto_approve)
    graph.add_node("wait_approval", wait_for_approval)
    graph.add_node("process_approval", process_approval)
    graph.add_node("execute", execute_task)

    graph.add_edge(START, "submit")
    graph.add_conditional_edges(
        "submit",
        check_auto_approval,
        {"auto": "auto_approve", "manual": "wait_approval"},
    )
    graph.add_edge("auto_approve", "execute")
    graph.add_edge("wait_approval", "process_approval")
    graph.add_edge("process_approval", "execute")
    graph.add_edge("execute", END)

    checkpointer = MemorySaver()

    # wait_approval 실행 후 중단
    return graph.compile(
        checkpointer=checkpointer,
        interrupt_after=["wait_approval"],
    )
```

## 사용 예시

```python
app = create_approval_graph()

# 1단계: 요청 제출 (자동으로 중단됨)
config = {"configurable": {"thread_id": "request-1"}}
result = app.invoke({
    "task": "서버 장비 구매",
    "amount": 2_000_000,
    "status": "",
    "approver": "",
    "logs": [],
}, config)

print(result["logs"])
# ['📝 요청 제출: 서버 장비 구매 (2,000,000원)',
#  '⏳ 관리자 승인 대기 중...']

# 2단계: 관리자가 상태 업데이트 후 재개
app.update_state(config, {
    "status": "APPROVED",
    "approver": "김팀장"
})

# 3단계: 실행 재개
result = app.invoke(None, config)

print(result["logs"])
# [..., '✅ 승인 완료 (승인자: 김팀장)', '🚀 작업 실행 완료: 서버 장비 구매']
```

## 그래프 구조

```mermaid
graph TD
    START --> submit
    submit -->|auto| auto_approve
    submit -->|manual| wait_approval
    auto_approve --> execute
    wait_approval -->|"⏸️ INTERRUPT"| process_approval
    process_approval --> execute
    execute --> END
```

## 주요 메서드

| 메서드 | 설명 |
|--------|------|
| `app.get_state(config)` | 현재 상태 조회 |
| `app.update_state(config, values)` | 상태 업데이트 |
| `app.invoke(None, config)` | 중단된 지점에서 재개 |
| `app.get_state_history(config)` | 상태 히스토리 조회 |

## 활용 사례

- **승인 워크플로우**: 결재, 검토 프로세스
- **위험 작업 확인**: 삭제, 배포 전 승인
- **데이터 검증**: 사람이 데이터 확인 후 진행
- **AI 결과 검토**: LLM 출력 검토 후 최종 응답

## 다음 단계

[08. Parallel Execution](./08-parallel-execution)에서 병렬 실행 패턴을 배웁니다.
