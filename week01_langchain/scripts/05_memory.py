"""
Week 01 — Script 05: Memory & 고급 기능
실행: python 05_memory.py
"""
import os
from dotenv import load_dotenv
load_dotenv()

from dataclasses import dataclass
from pydantic import BaseModel, Field, ValidationError
from typing import Literal

from langchain.chat_models import init_chat_model
from langchain.tools import tool
from langchain.agents import create_agent
from langchain.agents.middleware import wrap_model_call
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore

MENU = """
┌──────────────────────────────────────────────────────┐
│   Week 01 · Script 05 — Memory & 고급 기능           │
├──────────────────────────────────────────────────────┤
│  1  InMemoryStore        키-값 저장소 CRUD            │
│  2  Long-term Memory     세션 간 기억 유지 Agent      │
│  3  Structured Output    분석 Agent (Pydantic)        │
│  4  ValidationError      오류 처리 및 폴백 전략       │
│  5  IT 헬프데스크        비은행 도메인 Agent          │
│  0  종료                                              │
└──────────────────────────────────────────────────────┘"""


def run_store_crud():
    print("\n  InMemoryStore CRUD 데모입니다.")
    customer_id = input("  고객 ID (기본: C001): ").strip() or "C001"
    ns = (customer_id, "consulting")

    store = InMemoryStore()
    print(f"\n  [put] 고객 {customer_id} 메모리 저장 중...")
    store.put(ns, "pref_001", {"facts": ["안정투자 선호", "월 저축 300만원"]})
    store.put(ns, "history_001", {"facts": ["2024-03 정기예금 5천만원", "2024-09 학자금 펀드"]})
    print("  저장 완료")

    print("\n  [get] pref_001 조회:")
    item = store.get(ns, "pref_001")
    print(f"  {item.value}")

    print("\n  [search] 전체 조회:")
    items = store.search(ns)
    for it in items:
        print(f"  키={it.key}: {it.value['facts']}")

    print("\n  [delete] pref_001 삭제:")
    store.delete(ns, "pref_001")
    print(f"  삭제 후 건수: {len(store.search(ns))}")

    store.put(ns, "pref_001", {"facts": ["안정투자 선호", "월 저축 300만원"]})
    print("  [put] 복원 완료")


def run_ltm_agent(model):
    print("\n  고객 메모리를 저장한 뒤, Agent가 기억을 반영해 응답하는지 확인합니다.")
    cid = input("  고객 ID (기본: C001): ").strip() or "C001"
    ns = (cid, "consulting")

    store = InMemoryStore()
    store.put(ns, "pref_001", {"facts": ["안정투자 선호", "월 저축 300만원"]})
    store.put(ns, "history_001", {"facts": ["2024-03 정기예금 5천만원", "2024-09 학자금 펀드"]})
    print(f"  [{cid}] 메모리 저장 완료. 이제 Agent에게 상품 추천을 요청해보세요.\n")

    @dataclass
    class CustCtx:
        customer_id: str

    @wrap_model_call
    def inject_memory(request, handler):
        ctx = request.runtime.context
        memories = request.runtime.store.search((ctx.customer_id, "consulting"))
        facts = [f for item in memories for f in item.value.get("facts", [])]
        mem_text = "\n- ".join(facts) if facts else "없음"
        prompt = f"당신은 은행 전담 PB입니다.\n\n[장기 기억]\n- {mem_text}"
        return handler(request.override(system_prompt=prompt))

    ltm_agent = create_agent(
        model=model, tools=[], store=store, context_schema=CustCtx,
        middleware=[inject_memory]
    )

    msg = input("  질문 (기본: 저한테 맞는 금융 상품 추천해주세요.): ").strip()
    if not msg:
        msg = "저한테 맞는 금융 상품 추천해주세요."
    print("  처리 중...")
    r = ltm_agent.invoke(
        {"messages": [{"role": "user", "content": msg}]},
        context=CustCtx(customer_id=cid)
    )
    print(f"\n  PB 답변:\n{r['messages'][-1].content}")


def run_structured_agent(model):
    class InquiryAnalysis(BaseModel):
        intent: Literal["상품문의", "불만접수", "업무요청", "정보확인", "기타"]
        sentiment: Literal["긍정", "부정", "중립"]
        priority: Literal["긴급", "높음", "보통", "낮음"]
        summary: str
        recommended_action: str

    from langchain.agents.middleware import LLMToolEmulator

    @tool
    def read_inquiry() -> str:
        """고객 문의를 조회합니다."""
        return "문의 조회 완료"

    analysis_agent = create_agent(
        model="gpt-4o-mini", tools=[read_inquiry],
        middleware=[LLMToolEmulator(model="gpt-4o-mini")],
        response_format=InquiryAnalysis,
    )

    print("\n  고객 문의를 입력하면 intent·sentiment·priority를 분석합니다.")
    print("  빈 줄 입력 시 종료\n")

    while True:
        q = input("  문의: ").strip()
        if not q:
            break
        print("  분석 중...")
        r = analysis_agent.invoke({"messages": [{"role": "user", "content": q}]})
        a = r["structured_response"]
        print(f"  우선순위   : {a.priority}")
        print(f"  의도       : {a.intent}  ({a.sentiment})")
        print(f"  요약       : {a.summary}")
        print(f"  권장 조치  : {a.recommended_action}\n")


def run_validation_error():
    class SampleModel(BaseModel):
        sentiment: Literal["긍정", "부정", "중립"]
        priority: Literal["긴급", "높음", "보통", "낮음"]
        summary: str

    print("\n  Pydantic Literal 검증 오류를 시뮬레이션합니다.")
    print("  sentiment 허용값: ['긍정', '부정', '중립']")
    bad_val = input("  테스트할 sentiment 값 (예: '보통', 'normal'): ").strip() or "보통"

    print(f"\n  sentiment='{bad_val}' 로 객체 생성 시도...")
    try:
        SampleModel(sentiment=bad_val, priority="보통", summary="테스트")
        print("  생성 성공 (허용된 값입니다)")
    except ValidationError as e:
        print("  ValidationError 발생!")
        for err in e.errors():
            print(f"    필드   : {err['loc'][0]}")
            print(f"    입력값 : {err['input']}")
            print(f"    메시지 : {err['msg']}")
        print("\n  폴백 전략: 안전한 기본값 객체 반환")
        fallback = SampleModel(sentiment="중립", priority="보통", summary="자동 분석 실패 — 수동 검토 필요")
        print(f"  폴백 결과: {fallback.sentiment} / {fallback.priority} / {fallback.summary}")


def run_it_helpdesk(model):
    class ITTicket(BaseModel):
        category: Literal["하드웨어", "소프트웨어", "네트워크", "보안", "계정", "기타"]
        priority: Literal["긴급", "높음", "보통", "낮음"]
        assigned_team: str
        summary: str

    from langchain.agents.middleware import LLMToolEmulator

    @tool
    def check_system_status(system_name: str) -> str:
        """사내 시스템 상태를 조회합니다."""
        status = {"VPN": "점검 중 (15:00 복구)", "이메일": "정상", "ERP": "정상"}
        return f"{system_name}: {status.get(system_name, '확인 불가')}"

    it_agent = create_agent(
        model="gpt-4o-mini",
        tools=[check_system_status],
        middleware=[LLMToolEmulator(model="gpt-4o-mini")],
        response_format=ITTicket,
        system_prompt="당신은 IT 헬프데스크 AI입니다. 문제를 분류하고 담당 팀을 배정하세요."
    )

    print("\n  IT 헬프데스크 Agent입니다. 장애 내용을 입력하세요.")
    print("  빈 줄 입력 시 종료\n")

    while True:
        case = input("  장애 내용: ").strip()
        if not case:
            break
        print("  분석 중...")
        r = it_agent.invoke({"messages": [{"role": "user", "content": case}]})
        t = r["structured_response"]
        print(f"  우선순위   : {t.priority}")
        print(f"  카테고리   : {t.category}")
        print(f"  담당 팀    : {t.assigned_team}")
        print(f"  요약       : {t.summary}\n")


def main():
    print("\n  모델 초기화 중...")
    model = init_chat_model("gpt-4o-mini")
    print(f"  모델 준비 완료: {model.model_name}")

    while True:
        print(MENU)
        choice = input("  선택 > ").strip()
        print()

        if choice == "0":
            print("  종료합니다.")
            break
        elif choice == "1":
            run_store_crud()
        elif choice == "2":
            run_ltm_agent(model)
        elif choice == "3":
            run_structured_agent(model)
        elif choice == "4":
            run_validation_error()
        elif choice == "5":
            run_it_helpdesk(model)
        else:
            print("  잘못된 입력입니다.")

        input("\n  [ Enter ] 메뉴로 돌아가기")


if __name__ == "__main__":
    main()
