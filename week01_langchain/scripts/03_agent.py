"""
Week 01 — Script 03: Tool & Agent
실행: python 03_agent.py
"""
import os
from dotenv import load_dotenv
load_dotenv()

from langchain.chat_models import init_chat_model
from langchain.tools import tool
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

MENU = """
┌──────────────────────────────────────────────────┐
│   Week 01 · Script 03 — Tool & Agent             │
├──────────────────────────────────────────────────┤
│  1  Tool 목록 확인   직접 호출 테스트             │
│  2  Agent 대화       Tool 자동 선택 (단발성)      │
│  3  System Prompt    Agent 행동 제어              │
│  4  Memory Agent     멀티턴 대화 기억 유지        │
│  0  종료                                          │
└──────────────────────────────────────────────────┘"""


@tool
def get_account_balance(account_number: str) -> str:
    """고객의 계좌 잔고를 조회합니다."""
    dummy = {
        "110-123-456789": "15,230,500원",
        "110-987-654321": "52,100,000원",
    }
    return f"계좌 {account_number}: {dummy.get(account_number, '조회 불가')}"


@tool
def calculate_loan_interest(principal: int, annual_rate: float, months: int) -> str:
    """대출 이자를 계산합니다. 원금(원), 연이율(%), 기간(개월)."""
    interest = principal * (annual_rate / 100) * (months / 12)
    monthly = (principal + interest) / months
    return f"원금: {principal:,}원 | 이자: {interest:,.0f}원 | 월 상환: {monthly:,.0f}원"


@tool
def get_stock_price(ticker: str) -> str:
    """주식 현재가를 조회합니다."""
    prices = {
        "삼성전자": "78,400원 (+1.2%)",
        "AAPL":    "$189.30 (+0.5%)",
        "NVDA":    "$875.40 (+3.2%)",
    }
    return f"{ticker}: {prices.get(ticker, '정보 없음')}"


@tool
def get_weather(city: str) -> str:
    """도시의 현재 날씨를 조회합니다."""
    weather = {
        "서울": "22°C, 맑음, 습도 45%",
        "부산": "25°C, 구름 조금, 습도 60%",
    }
    return f"{city}: {weather.get(city, '정보 없음')}"


TOOLS = [get_account_balance, calculate_loan_interest, get_stock_price, get_weather]


def show_tools():
    print("  등록된 Tool 목록:")
    for t in TOOLS:
        print(f"    {t.name}()  —  {t.description}")

    print("\n  직접 호출 테스트 결과:")
    print(f"    {get_account_balance.invoke({'account_number': '110-123-456789'})}")
    print(f"    {calculate_loan_interest.invoke({'principal': 100_000_000, 'annual_rate': 4.5, 'months': 36})}")
    print(f"    {get_stock_price.invoke({'ticker': '삼성전자'})}")
    print(f"    {get_weather.invoke({'city': '서울'})}")


def run_agent_chat(model):
    print("\n  Agent에게 자유롭게 질문하세요. (빈 줄 입력 시 종료)")
    print("  예: '삼성전자 주가랑 서울 날씨 알려줘'")
    print("  예: '2억원 4.5% 3년 대출 이자 계산해줘'\n")
    agent = create_agent(model=model, tools=TOOLS)

    while True:
        msg = input("  질문: ").strip()
        if not msg:
            break
        print("  처리 중...")
        result = agent.invoke({"messages": [{"role": "user", "content": msg}]})

        print("  ─── 실행 흐름 ───")
        for m in result["messages"]:
            if hasattr(m, 'tool_calls') and m.tool_calls:
                for tc in m.tool_calls:
                    print(f"    Tool 호출: {tc['name']}({tc['args']})")
            elif m.type == "tool":
                print(f"    Tool 결과: {m.content[:80]}")
        print("  ─── 최종 답변 ───")
        print(f"  {result['messages'][-1].content}\n")


def run_system_prompt_agent(model):
    print("\n  System Prompt로 Agent 행동을 제어합니다.")
    print("  (빈 줄 입력 시 기본 프롬프트 사용)\n")
    prompt = input("  System Prompt: ").strip()
    if not prompt:
        prompt = (
            "당신은 은행 여신 전문 상담사입니다.\n"
            "1. 항상 '고객님'으로 호칭하세요.\n"
            "2. 수치는 반드시 도구를 사용해 계산하세요.\n"
            "3. 답변 마지막에 '※ 실제 조건은 심사 결과에 따라 달라질 수 있습니다.' 추가."
        )
        print("  기본 프롬프트 적용.")

    agent = create_agent(
        model=model,
        tools=[calculate_loan_interest, get_account_balance],
        system_prompt=prompt
    )
    msg = input("\n  질문: ").strip()
    if not msg:
        msg = "2억원을 연 3.8%로 30년 대출하면 이자가 얼마인가요?"
        print(f"  기본 질문: {msg}")

    print("  처리 중...")
    result = agent.invoke({"messages": [{"role": "user", "content": msg}]})
    print(f"\n  답변:\n{result['messages'][-1].content}")


def run_memory_agent(model):
    print("\n  Memory Agent입니다. 이름 등 정보를 알려주고 기억하는지 확인해보세요.")
    print("  빈 줄 입력 시 종료됩니다.\n")

    memory_agent = create_agent(
        model=model,
        tools=TOOLS,
        checkpointer=InMemorySaver(),
        system_prompt="당신은 은행 종합 금융 상담사입니다. 고객 이름을 기억하세요."
    )
    config = {"configurable": {"thread_id": "session_001"}}

    while True:
        msg = input("  나  : ").strip()
        if not msg:
            break
        result = memory_agent.invoke(
            {"messages": [{"role": "user", "content": msg}]}, config
        )
        print(f"  AI  : {result['messages'][-1].content}\n")


def main():
    print("\n  모델 및 Tool 초기화 중...")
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
            show_tools()
        elif choice == "2":
            run_agent_chat(model)
        elif choice == "3":
            run_system_prompt_agent(model)
        elif choice == "4":
            run_memory_agent(model)
        else:
            print("  잘못된 입력입니다.")

        input("\n  [ Enter ] 메뉴로 돌아가기")


if __name__ == "__main__":
    main()
