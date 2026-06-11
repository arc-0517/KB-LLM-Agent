"""
Week 01 — Script 02: Prompt Template & LCEL 체인
실행: python 02_chain.py
"""
import os
from dotenv import load_dotenv
load_dotenv()

from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from pydantic import BaseModel, Field
from typing import Literal
from datetime import date

MENU = """
┌────────────────────────────────────────────────────────┐
│   Week 01 · Script 02 — Prompt Template & LCEL 체인    │
├────────────────────────────────────────────────────────┤
│  1  ChatPromptTemplate   변수화된 프롬프트              │
│  2  LCEL 체인            prompt | model | parser        │
│  3  RunnablePassthrough  today 자동 주입                │
│  4  Structured Output    Pydantic 기반 JSON 응답        │
│  5  여신심사 요약 체인   실무 체인 예시                 │
│  0  종료                                                │
└────────────────────────────────────────────────────────┘"""


def run_prompt_template(model):
    print("\n  금융 상품을 특정 대상에게 설명하는 ChatPromptTemplate 체인입니다.")
    product = input("  금융 상품명 (예: 주택담보대출, IRP): ").strip()
    if not product:
        product = "주택담보대출"
        print(f"  기본값: {product}")
    audience = input("  설명 대상 (예: 30대 직장인, 은퇴 준비자): ").strip()
    if not audience:
        audience = "30대 직장인"
        print(f"  기본값: {audience}")

    prompt = ChatPromptTemplate.from_messages([
        ("system", "당신은 금융 전문가입니다. {audience} 눈높이에서 설명하세요."),
        ("human", "{product}에 대해 설명해주세요.")
    ])
    print("\n  처리 중...")
    result = model.invoke(prompt.invoke({"product": product, "audience": audience}))
    print(f"\n  [{product} / {audience}]\n  {result.content}")


def run_lcel_chain(model, parser):
    print("\n  금융·기술 용어를 쉽게 설명하는 LCEL 체인입니다.")
    print("  체인 구조: ChatPromptTemplate | model | StrOutputParser")
    term = input("  용어 (예: LTV, REST API, ETF): ").strip()
    if not term:
        term = "ETF"
        print(f"  기본값: {term}")
    audience = input("  설명 대상 (예: 투자 초보자, 기획자): ").strip()
    if not audience:
        audience = "투자 초보자"
        print(f"  기본값: {audience}")

    chain = (
        ChatPromptTemplate.from_messages([
            ("system", "당신은 금융 용어 해설 전문가입니다."),
            ("human", "'{term}'을(를) {audience}에게 쉽게 설명해주세요.")
        ])
        | model
        | parser
    )
    print("\n  처리 중...")
    result = chain.invoke({"term": term, "audience": audience})
    print(f"\n  [{term}]\n  {result}")


def run_passthrough(model, parser):
    print("\n  RunnablePassthrough.assign 으로 오늘 날짜를 자동 주입하는 체인입니다.")
    topic = input("  주제 (예: 연말 절세 전략, 비상금 마련): ").strip()
    if not topic:
        topic = "연말 절세 전략"
        print(f"  기본값: {topic}")

    chain = (
        RunnablePassthrough.assign(today=lambda _: str(date.today()))
        | ChatPromptTemplate.from_messages([
            ("human", "오늘({today}) 기준으로 '{topic}' 관련 금융 조언을 해주세요.")
        ])
        | model
        | parser
    )
    print("\n  처리 중...")
    result = chain.invoke({"topic": topic})
    print(f"\n  {result}")


def run_structured_output(model):
    class CustomerInquiry(BaseModel):
        """고객 문의 분류 결과"""
        category: Literal["여신", "수신", "카드", "외환", "IT", "기타"] = Field(description="카테고리")
        urgency: Literal["긴급", "보통", "낮음"] = Field(description="긴급도")
        summary: str = Field(description="한 줄 요약")
        recommended_department: str = Field(description="안내 부서")

    structured_model = model.with_structured_output(CustomerInquiry)

    print("\n  고객 문의를 입력하면 카테고리·긴급도·담당 부서로 분류합니다.")
    print("  빈 줄 입력 시 종료\n")

    while True:
        inquiry = input("  문의 내용: ").strip()
        if not inquiry:
            break
        print("  분석 중...")
        r = structured_model.invoke(inquiry)
        print(f"  카테고리   : {r.category}")
        print(f"  긴급도     : {r.urgency}")
        print(f"  요약       : {r.summary}")
        print(f"  안내 부서  : {r.recommended_department}\n")


def run_loan_review(model, parser):
    print("\n  여신심사 요약 체인입니다. 신청인 정보를 입력하세요.")
    print("  (각 항목에서 Enter를 누르면 기본값이 사용됩니다)\n")
    name      = input("  신청인 이름 (기본: 박지훈): ").strip() or "박지훈"
    loan_type = input("  대출 유형 (기본: 주택담보대출): ").strip() or "주택담보대출"
    amount    = input("  대출 금액 (기본: 3억원): ").strip() or "3억원"
    income    = input("  연소득 (기본: 7,000만원): ").strip() or "7,000만원"
    grade     = input("  신용등급 (기본: 2등급): ").strip() or "2등급"

    chain = (
        ChatPromptTemplate.from_messages([
            ("system",
             "당신은 은행 여신심사부 AI 보조 심사역입니다. "
             "반드시 [긍정 요인], [위험 요인], [종합 의견] 섹션으로 구분하세요."),
            ("human",
             "신청인: {name}\n대출 유형: {loan_type}\n금액: {amount}\n"
             "연소득: {income}\n신용등급: {grade}")
        ])
        | model
        | parser
    )
    print("\n  처리 중...")
    result = chain.invoke({
        "name": name, "loan_type": loan_type,
        "amount": amount, "income": income, "grade": grade
    })
    print(f"\n  심사 의견:\n{result}")


def main():
    print("\n  모델 초기화 중...")
    model = init_chat_model("gpt-4o-mini")
    parser = StrOutputParser()
    print(f"  모델 준비 완료: {model.model_name}")

    while True:
        print(MENU)
        choice = input("  선택 > ").strip()
        print()

        if choice == "0":
            print("  종료합니다.")
            break
        elif choice == "1":
            run_prompt_template(model)
        elif choice == "2":
            run_lcel_chain(model, parser)
        elif choice == "3":
            run_passthrough(model, parser)
        elif choice == "4":
            run_structured_output(model)
        elif choice == "5":
            run_loan_review(model, parser)
        else:
            print("  잘못된 입력입니다.")

        input("\n  [ Enter ] 메뉴로 돌아가기")


if __name__ == "__main__":
    main()
