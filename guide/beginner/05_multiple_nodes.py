"""
LangGraph 예제 05: Multiple Nodes (여러 노드 작업)
복잡한 워크플로우에서 여러 노드를 조합하는 패턴

이 예제에서 배우는 것:
- 복잡한 노드 구성
- 조건부 분기와 합류
- 실제 업무 시나리오 예시 (주문 처리)
"""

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


# === 노드 함수들 ===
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
    method = state["payment_method"]
    if method == "card":
        return "card"
    return "bank"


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
    return {
        "logs": ["❌ 주문이 취소되었습니다."],
    }


def prepare_shipping(state: OrderState) -> OrderState:
    """배송 준비"""
    return {
        "status": "SHIPPING_READY",
        "logs": ["✓ 배송 준비 완료"],
    }


def send_notification(state: OrderState) -> OrderState:
    """알림 발송"""
    return {
        "logs": [f"✓ 주문 #{state['order_id']} 알림 발송 완료"],
    }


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

    # 배송 준비 -> 알림 -> 완료
    graph.add_edge("shipping", "notify")
    graph.add_edge("notify", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile()


if __name__ == "__main__":
    print("=== Multiple Nodes 예제: 주문 처리 시스템 ===\n")

    app = create_order_graph()

    # 테스트 케이스 1: 정상 카드 결제
    print("--- 테스트 1: 카드 결제 ---")
    order1 = {
        "order_id": "ORD-001",
        "items": [
            {"name": "노트북", "price": 1500000, "quantity": 1},
            {"name": "마우스", "price": 50000, "quantity": 2},
        ],
        "total_price": 0,
        "status": "PENDING",
        "payment_method": "card",
        "logs": [],
    }
    result1 = app.invoke(order1)
    for log in result1["logs"]:
        print(f"  {log}")
    print()

    # 테스트 케이스 2: 계좌이체 결제
    print("--- 테스트 2: 계좌이체 ---")
    order2 = {
        "order_id": "ORD-002",
        "items": [{"name": "키보드", "price": 150000, "quantity": 1}],
        "total_price": 0,
        "status": "PENDING",
        "payment_method": "bank",
        "logs": [],
    }
    result2 = app.invoke(order2)
    for log in result2["logs"]:
        print(f"  {log}")
    print()

    # 테스트 케이스 3: 빈 주문 (실패)
    print("--- 테스트 3: 빈 주문 (실패 케이스) ---")
    order3 = {
        "order_id": "ORD-003",
        "items": [],
        "total_price": 0,
        "status": "PENDING",
        "payment_method": "card",
        "logs": [],
    }
    result3 = app.invoke(order3)
    for log in result3["logs"]:
        print(f"  {log}")

    # 그래프 구조 출력
    print("\n=== 그래프 구조 (Mermaid) ===")
    print(app.get_graph().draw_mermaid())
