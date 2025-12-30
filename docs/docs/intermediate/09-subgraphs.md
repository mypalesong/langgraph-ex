---
sidebar_position: 4
---

# 09. Subgraphs (서브그래프)

그래프를 모듈화하여 재사용 가능한 컴포넌트로 구성합니다.

## 학습 목표

- 서브그래프 정의 및 생성
- 부모-자식 그래프 연결
- 상태 공유 및 격리
- 복잡한 워크플로우의 모듈화

## 핵심 개념

### 서브그래프

독립적으로 컴파일된 그래프를 다른 그래프의 노드처럼 사용합니다.

```python
# 서브그래프 정의
subgraph = create_subgraph().compile()

# 부모 그래프에서 호출
def use_subgraph(state):
    result = subgraph.invoke(sub_state)
    return {"result": result}
```

## 예제: 데이터 파이프라인

검증과 변환을 각각 서브그래프로 분리합니다.

```
[부모] 데이터 수신 → [서브] 검증 → [서브] 변환 → [부모] 완료
```

## 검증 서브그래프

```python
class ValidationState(TypedDict):
    data: dict
    is_valid: bool
    errors: Annotated[list[str], operator.add]


def check_required_fields(state: ValidationState) -> ValidationState:
    """필수 필드 검증"""
    required = ["name", "email", "age"]
    missing = [f for f in required if f not in state["data"]]
    if missing:
        return {
            "is_valid": False,
            "errors": [f"필수 필드 누락: {', '.join(missing)}"],
        }
    return {"is_valid": True}


def check_email_format(state: ValidationState) -> ValidationState:
    """이메일 형식 검증"""
    if not state["is_valid"]:
        return {}
    email = state["data"].get("email", "")
    if "@" not in email:
        return {"is_valid": False, "errors": ["이메일 형식 오류"]}
    return {}


def create_validation_subgraph():
    graph = StateGraph(ValidationState)
    graph.add_node("check_required", check_required_fields)
    graph.add_node("check_email", check_email_format)
    graph.add_edge(START, "check_required")
    graph.add_edge("check_required", "check_email")
    graph.add_edge("check_email", END)
    return graph.compile()
```

## 변환 서브그래프

```python
class TransformState(TypedDict):
    data: dict
    transformed: dict


def normalize_name(state: TransformState) -> TransformState:
    """이름 정규화"""
    name = state["data"]["name"].strip().title()
    transformed = state.get("transformed", {})
    transformed["name"] = name
    return {"transformed": transformed}


def normalize_email(state: TransformState) -> TransformState:
    """이메일 정규화"""
    email = state["data"]["email"].strip().lower()
    transformed = state.get("transformed", {})
    transformed["email"] = email
    return {"transformed": transformed}


def create_transform_subgraph():
    graph = StateGraph(TransformState)
    graph.add_node("normalize_name", normalize_name)
    graph.add_node("normalize_email", normalize_email)
    graph.add_edge(START, "normalize_name")
    graph.add_edge("normalize_name", "normalize_email")
    graph.add_edge("normalize_email", END)
    return graph.compile()
```

## 부모 그래프

```python
# 컴파일된 서브그래프
validation_graph = create_validation_subgraph()
transform_graph = create_transform_subgraph()


class PipelineState(TypedDict):
    input_data: dict
    validation_result: dict
    transform_result: dict
    final_status: str


def run_validation(state: PipelineState) -> PipelineState:
    """검증 서브그래프 실행"""
    result = validation_graph.invoke({
        "data": state["input_data"],
        "is_valid": True,
        "errors": [],
    })
    return {
        "validation_result": {
            "is_valid": result["is_valid"],
            "errors": result["errors"],
        }
    }


def check_validation(state: PipelineState) -> str:
    """검증 결과에 따른 분기"""
    if state["validation_result"]["is_valid"]:
        return "transform"
    return "error"


def run_transform(state: PipelineState) -> PipelineState:
    """변환 서브그래프 실행"""
    result = transform_graph.invoke({
        "data": state["input_data"],
        "transformed": {},
    })
    return {"transform_result": result["transformed"]}


def create_pipeline_graph():
    graph = StateGraph(PipelineState)

    graph.add_node("validate", run_validation)
    graph.add_node("transform", run_transform)
    graph.add_node("error", lambda s: {"final_status": "ERROR"})
    graph.add_node("finalize", lambda s: {"final_status": "SUCCESS"})

    graph.add_edge(START, "validate")
    graph.add_conditional_edges(
        "validate",
        check_validation,
        {"transform": "transform", "error": "error"}
    )
    graph.add_edge("transform", "finalize")
    graph.add_edge("error", END)
    graph.add_edge("finalize", END)

    return graph.compile()
```

## 실행 결과

### 정상 데이터

```python
result = pipeline.invoke({
    "input_data": {
        "name": "  hong gil dong  ",
        "email": "HONG@Example.COM",
        "age": 30,
    },
    ...
})

# 변환 결과: {'name': 'Hong Gil Dong', 'email': 'hong@example.com'}
# 최종 상태: SUCCESS
```

### 유효하지 않은 데이터

```python
result = pipeline.invoke({
    "input_data": {
        "name": "Kim",
        # email 누락
        "age": 25,
    },
    ...
})

# 검증 오류: 필수 필드 누락: email
# 최종 상태: ERROR
```

## 그래프 구조

```mermaid
graph TD
    subgraph Parent["부모 그래프"]
        START --> validate
        validate -->|valid| transform
        validate -->|invalid| error
        transform --> finalize
        error --> END
        finalize --> END
    end

    subgraph Validation["검증 서브그래프"]
        V1[check_required] --> V2[check_email]
    end

    subgraph Transform["변환 서브그래프"]
        T1[normalize_name] --> T2[normalize_email]
    end

    validate -.-> Validation
    transform -.-> Transform
```

## 서브그래프 활용 이점

| 이점 | 설명 |
|------|------|
| 재사용성 | 여러 파이프라인에서 동일 서브그래프 사용 |
| 테스트 용이성 | 서브그래프를 독립적으로 테스트 |
| 유지보수성 | 복잡한 로직을 작은 단위로 분리 |
| 상태 격리 | 서브그래프 내부 상태가 부모에 노출되지 않음 |

## 다음 단계

[10. Memory & Persistence](./10-memory-persistence)에서 상태 저장과 복원을 배웁니다.
