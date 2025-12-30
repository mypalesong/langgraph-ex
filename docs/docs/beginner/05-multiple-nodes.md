---
sidebar_position: 5
---

# 05. Multiple Nodes (복잡한 노드 구성)

복잡한 워크플로우에서 여러 노드를 조합하는 패턴입니다.

## 학습 목표

- 복잡한 노드 구성
- 조건부 분기와 합류
- 실제 업무 시나리오 (주문 처리)

## 시나리오: 주문 처리 시스템

실제 비즈니스 로직을 담은 주문 처리 워크플로우를 구현합니다.

```
주문 → 검증 → 금액 계산 → 결제(카드/계좌) → 배송 준비 → 알림 → 완료
```

## 전체 코드

```python
from typing import TypedDict, Annotated, Literal
from langgraph.graph import StateGraph, START, END
import operator


class OrderState(TypedDict):
    order_id: str
    items: list[dict]
    total_price: float
    status: str
    payment_method: str
    logs: Annotated[list[str], operator.add]


def validate_order(state: OrderState) -> OrderState:
    """주문 유효성 검증"""
    items = state["items"]
    if not items:
        return {
            "status": "INVALID",
            "logs": ["❌ 주문 실패: 상품이 없습니다."],
        }
    return {
        "status": "VALIDATED",
        "logs": [f"✓ 주문 검증 완료 (상품 {len(items)}개)"],
    }


def calculate_total(state: OrderState) -> OrderState:
    """총 금액 계산"""
    total = sum(item["price"] * item["quantity"] for item in state["items"])
    return {
        "total_price": total,
        "logs": [f"✓ 총 금액 계산: {total:,}원"],
    }


def route_payment(state: OrderState) -> Literal["card", "bank", "invalid"]:
    """결제 방식에 따른 라우팅"""
    if state["status"] == "INVALID":
        return "invalid"
    return state["payment_method"]


def process_card_payment(state: OrderState) -> OrderState:
    """카드 결제 처리"""
    return {
        "status": "PAID_CARD",
        "logs": [f"✓ 카드 결제 완료: {state['total_price']:,}원"],
    }


def process_bank_payment(state: OrderState) -> OrderState:
    """계좌이체 결제 처리"""
    return {
        "status": "PAID_BANK",
        "logs": [f"✓ 계좌이체 완료: {state['total_price']:,}원"],
    }


def handle_invalid(state: OrderState) -> OrderState:
    """유효하지 않은 주문 처리"""
    return {"logs": ["❌ 주문이 취소되었습니다."]}


def prepare_shipping(state: OrderState) -> OrderState:
    """배송 준비"""
    return {
        "status": "SHIPPING_READY",
        "logs": ["✓ 배송 준비 완료"],
    }


def send_notification(state: OrderState) -> OrderState:
    """알림 발송"""
    return {"logs": [f"✓ 주문 #{state['order_id']} 알림 발송 완료"]}


def finalize_order(state: OrderState) -> OrderState:
    """주문 완료"""
    final_status = "COMPLETED" if "PAID" in state["status"] else "CANCELLED"
    return {
        "status": final_status,
        "logs": [f"=== 주문 최종 상태: {final_status} ==="],
    }


def create_order_graph():
    graph = StateGraph(OrderState)

    # 노드 추가
    graph.add_node("validate", validate_order)
    graph.add_node("calculate", calculate_total)
    graph.add_node("card_payment", process_card_payment)
    graph.add_node("bank_payment", process_bank_payment)
    graph.add_node("invalid_handler", handle_invalid)
    graph.add_node("shipping", prepare_shipping)
    graph.add_node("notify", send_notification)
    graph.add_node("finalize", finalize_order)

    # 엣지 구성
    graph.add_edge(START, "validate")
    graph.add_edge("validate", "calculate")

    # 결제 방식에 따른 조건부 분기
    graph.add_conditional_edges(
        "calculate",
        route_payment,
        {
            "card": "card_payment",
            "bank": "bank_payment",
            "invalid": "invalid_handler",
        },
    )

    # 결제 완료 후 배송 준비
    graph.add_edge("card_payment", "shipping")
    graph.add_edge("bank_payment", "shipping")
    graph.add_edge("invalid_handler", "finalize")

    # 배송 준비 → 알림 → 완료
    graph.add_edge("shipping", "notify")
    graph.add_edge("notify", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile()
```

## 실행 결과

### 정상 카드 결제

```
✓ 주문 검증 완료 (상품 2개)
✓ 총 금액 계산: 1,600,000원
✓ 카드 결제 완료: 1,600,000원
✓ 배송 준비 완료
✓ 주문 #ORD-001 알림 발송 완료
=== 주문 최종 상태: COMPLETED ===
```

### 빈 주문 (실패)

```
❌ 주문 실패: 상품이 없습니다.
✓ 총 금액 계산: 0원
❌ 주문이 취소되었습니다.
=== 주문 최종 상태: CANCELLED ===
```

## 그래프 구조

```mermaid
graph TD
    START --> validate
    validate --> calculate
    calculate -->|card| card_payment
    calculate -->|bank| bank_payment
    calculate -->|invalid| invalid_handler
    card_payment --> shipping
    bank_payment --> shipping
    invalid_handler --> finalize
    shipping --> notify
    notify --> finalize
    finalize --> END
```

## 설계 포인트

### 1. 합류 지점 (Convergence)

여러 분기가 하나의 노드로 합류합니다:
- `card_payment`, `bank_payment` → `shipping`
- `shipping`, `invalid_handler` → `finalize`

### 2. 에러 경로 분리

정상 경로와 에러 경로를 별도로 구성하여 에러 처리를 명확하게 합니다.

### 3. 로그 누적

`Annotated[list[str], operator.add]`를 사용하여 모든 단계의 로그가 누적됩니다.

## 다음 단계

기초 과정을 완료했습니다! [중급 과정](../intermediate/06-agent-tools)에서 더 고급 패턴을 학습하세요.
