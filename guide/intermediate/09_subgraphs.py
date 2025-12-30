"""
LangGraph 예제 09: Subgraphs (서브그래프)
그래프를 모듈화하여 재사용 가능한 컴포넌트로 구성

이 예제에서 배우는 것:
- 서브그래프 정의 및 생성
- 부모-자식 그래프 연결
- 상태 공유 및 격리
- 복잡한 워크플로우의 모듈화
"""

from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
import operator


# === 서브그래프 1: 데이터 검증 ===
class ValidationState(TypedDict):
    data: dict
    is_valid: bool
    errors: Annotated[list[str], operator.add]


def check_required_fields(state: ValidationState) -> ValidationState:
    """필수 필드 검증"""
    data = state["data"]
    required = ["name", "email", "age"]
    missing = [f for f in required if f not in data or not data[f]]

    if missing:
        return {
            "is_valid": False,
            "errors": [f"필수 필드 누락: {', '.join(missing)}"],
        }
    return {"is_valid": True, "errors": []}


def check_email_format(state: ValidationState) -> ValidationState:
    """이메일 형식 검증"""
    if not state["is_valid"]:
        return {}

    email = state["data"].get("email", "")
    if "@" not in email or "." not in email:
        return {
            "is_valid": False,
            "errors": ["이메일 형식이 올바르지 않습니다."],
        }
    return {}


def check_age_range(state: ValidationState) -> ValidationState:
    """나이 범위 검증"""
    if not state["is_valid"]:
        return {}

    age = state["data"].get("age", 0)
    if not isinstance(age, int) or age < 0 or age > 150:
        return {
            "is_valid": False,
            "errors": ["나이가 유효하지 않습니다. (0-150)"],
        }
    return {}


def create_validation_subgraph():
    """검증 서브그래프 생성"""
    graph = StateGraph(ValidationState)

    graph.add_node("check_required", check_required_fields)
    graph.add_node("check_email", check_email_format)
    graph.add_node("check_age", check_age_range)

    graph.add_edge(START, "check_required")
    graph.add_edge("check_required", "check_email")
    graph.add_edge("check_email", "check_age")
    graph.add_edge("check_age", END)

    return graph.compile()


# === 서브그래프 2: 데이터 변환 ===
class TransformState(TypedDict):
    data: dict
    transformed: dict


def normalize_name(state: TransformState) -> TransformState:
    """이름 정규화"""
    data = state["data"]
    name = data.get("name", "").strip().title()
    transformed = state.get("transformed", {}).copy()
    transformed["name"] = name
    return {"transformed": transformed}


def normalize_email(state: TransformState) -> TransformState:
    """이메일 정규화"""
    data = state["data"]
    email = data.get("email", "").strip().lower()
    transformed = state.get("transformed", {}).copy()
    transformed["email"] = email
    return {"transformed": transformed}


def add_metadata(state: TransformState) -> TransformState:
    """메타데이터 추가"""
    from datetime import datetime

    transformed = state.get("transformed", {}).copy()
    transformed["age"] = state["data"].get("age")
    transformed["created_at"] = datetime.now().isoformat()
    transformed["version"] = "1.0"
    return {"transformed": transformed}


def create_transform_subgraph():
    """변환 서브그래프 생성"""
    graph = StateGraph(TransformState)

    graph.add_node("normalize_name", normalize_name)
    graph.add_node("normalize_email", normalize_email)
    graph.add_node("add_metadata", add_metadata)

    graph.add_edge(START, "normalize_name")
    graph.add_edge("normalize_name", "normalize_email")
    graph.add_edge("normalize_email", "add_metadata")
    graph.add_edge("add_metadata", END)

    return graph.compile()


# === 부모 그래프: 전체 파이프라인 ===
class PipelineState(TypedDict):
    input_data: dict
    validation_result: dict
    transform_result: dict
    final_status: str
    logs: Annotated[list[str], operator.add]


# 컴파일된 서브그래프
validation_graph = create_validation_subgraph()
transform_graph = create_transform_subgraph()


def receive_data(state: PipelineState) -> PipelineState:
    """데이터 수신"""
    return {"logs": ["📥 데이터 수신 완료"]}


def run_validation(state: PipelineState) -> PipelineState:
    """검증 서브그래프 실행"""
    result = validation_graph.invoke(
        {
            "data": state["input_data"],
            "is_valid": True,
            "errors": [],
        }
    )
    return {
        "validation_result": {
            "is_valid": result["is_valid"],
            "errors": result["errors"],
        },
        "logs": [f"✅ 검증 완료: {'통과' if result['is_valid'] else '실패'}"],
    }


def check_validation_result(state: PipelineState) -> str:
    """검증 결과에 따른 분기"""
    if state["validation_result"]["is_valid"]:
        return "transform"
    return "error"


def run_transform(state: PipelineState) -> PipelineState:
    """변환 서브그래프 실행"""
    result = transform_graph.invoke(
        {
            "data": state["input_data"],
            "transformed": {},
        }
    )
    return {
        "transform_result": result["transformed"],
        "logs": ["🔄 데이터 변환 완료"],
    }


def handle_error(state: PipelineState) -> PipelineState:
    """오류 처리"""
    errors = state["validation_result"]["errors"]
    return {
        "final_status": "ERROR",
        "logs": [f"❌ 오류: {', '.join(errors)}"],
    }


def finalize(state: PipelineState) -> PipelineState:
    """최종 처리"""
    return {
        "final_status": "SUCCESS",
        "logs": ["🎉 파이프라인 완료"],
    }


def create_pipeline_graph():
    """부모 파이프라인 그래프 생성"""
    graph = StateGraph(PipelineState)

    # 노드 추가 (서브그래프를 호출하는 노드 포함)
    graph.add_node("receive", receive_data)
    graph.add_node("validate", run_validation)
    graph.add_node("transform", run_transform)
    graph.add_node("error", handle_error)
    graph.add_node("finalize", finalize)

    # 엣지 구성
    graph.add_edge(START, "receive")
    graph.add_edge("receive", "validate")

    # 검증 결과에 따른 조건부 분기
    graph.add_conditional_edges(
        "validate",
        check_validation_result,
        {
            "transform": "transform",
            "error": "error",
        },
    )

    graph.add_edge("transform", "finalize")
    graph.add_edge("error", END)
    graph.add_edge("finalize", END)

    return graph.compile()


if __name__ == "__main__":
    print("=== Subgraphs 예제 ===\n")

    pipeline = create_pipeline_graph()

    # === 테스트 1: 정상 데이터 ===
    print("--- 테스트 1: 정상 데이터 ---")
    result = pipeline.invoke(
        {
            "input_data": {
                "name": "  hong gil dong  ",
                "email": "HONG@Example.COM",
                "age": 30,
            },
            "validation_result": {},
            "transform_result": {},
            "final_status": "",
            "logs": [],
        }
    )

    print("처리 로그:")
    for log in result["logs"]:
        print(f"  {log}")
    print(f"\n변환 결과: {result['transform_result']}")
    print(f"최종 상태: {result['final_status']}\n")

    # === 테스트 2: 유효하지 않은 데이터 (필수 필드 누락) ===
    print("--- 테스트 2: 필수 필드 누락 ---")
    result = pipeline.invoke(
        {
            "input_data": {
                "name": "Kim",
                # email 누락
                "age": 25,
            },
            "validation_result": {},
            "transform_result": {},
            "final_status": "",
            "logs": [],
        }
    )

    print("처리 로그:")
    for log in result["logs"]:
        print(f"  {log}")
    print(f"최종 상태: {result['final_status']}\n")

    # === 테스트 3: 유효하지 않은 이메일 ===
    print("--- 테스트 3: 유효하지 않은 이메일 ---")
    result = pipeline.invoke(
        {
            "input_data": {
                "name": "Park",
                "email": "invalid-email",
                "age": 28,
            },
            "validation_result": {},
            "transform_result": {},
            "final_status": "",
            "logs": [],
        }
    )

    print("처리 로그:")
    for log in result["logs"]:
        print(f"  {log}")
    print(f"최종 상태: {result['final_status']}")

    # 그래프 구조
    print("\n=== 파이프라인 그래프 구조 (Mermaid) ===")
    print(pipeline.get_graph().draw_mermaid())

    print("\n=== 검증 서브그래프 구조 (Mermaid) ===")
    print(validation_graph.get_graph().draw_mermaid())
