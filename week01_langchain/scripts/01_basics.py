"""
Week 01 — Script 01: LangChain 기초
실행: python 01_basics.py
"""
import os, time
from dotenv import load_dotenv
load_dotenv()

from langchain.chat_models import init_chat_model
from langchain.messages import SystemMessage, HumanMessage, AIMessage

MENU = """
┌──────────────────────────────────────────┐
│   Week 01 · Script 01 — LangChain 기초   │
├──────────────────────────────────────────┤
│  1  invoke()       단일 응답              │
│  2  stream()       실시간 스트리밍        │
│  3  batch()        다중 질문 병렬 처리    │
│  4  SystemMessage  역할 부여              │
│  5  멀티턴 대화    맥락 유지              │
│  0  종료                                  │
└──────────────────────────────────────────┘"""


def run_invoke(model):
    msg = input("\n  질문: ").strip()
    if not msg:
        return
    print("  처리 중...", end="", flush=True)
    start = time.time()
    response = model.invoke(msg)
    elapsed = time.time() - start
    tokens = response.usage_metadata
    print(f"\r  응답: {response.content}")
    print(f"  ({elapsed:.2f}s  입력 {tokens['input_tokens']}토큰  출력 {tokens['output_tokens']}토큰)")


def run_stream(model):
    msg = input("\n  질문: ").strip()
    if not msg:
        return
    print("  응답: ", end="", flush=True)
    for chunk in model.stream(msg):
        print(chunk.text, end="", flush=True)
    print()


def run_batch(model):
    print("\n  질문을 여러 줄 입력하세요 (빈 줄 입력 시 완료):")
    questions = []
    while True:
        line = input(f"  Q{len(questions) + 1}: ").strip()
        if not line:
            break
        questions.append(line)
    if not questions:
        print("  질문이 없습니다.")
        return
    print(f"\n  {len(questions)}개 질문을 병렬 처리 중...")
    start = time.time()
    responses = model.batch(questions)
    elapsed = time.time() - start
    print(f"  완료: {elapsed:.2f}s\n")
    for i, (q, r) in enumerate(zip(questions, responses), 1):
        print(f"  Q{i}: {q}")
        print(f"  A{i}: {r.content[:150]}{'...' if len(r.content) > 150 else ''}\n")


def run_system_message(model):
    print("\n  역할(system prompt)을 입력하세요.")
    print("  (빈 줄 입력 시 기본값: 은행 여신 전문 상담사)")
    role = input("  역할: ").strip()
    if not role:
        role = "당신은 은행 여신 전문 상담사입니다. 간결하고 정확하게 답변하세요."
        print(f"  기본값 적용: {role}")
    msg = input("  질문: ").strip()
    if not msg:
        return
    response = model.invoke([SystemMessage(role), HumanMessage(msg)])
    print(f"\n  답변: {response.content}")


def run_multiturn(model):
    print("\n  멀티턴 대화를 시작합니다. 빈 줄 입력 시 종료됩니다.")
    print("  (먼저 이름이나 정보를 알려주고, 나중에 기억하는지 확인해보세요)\n")
    history = []
    while True:
        user_input = input("  나  : ").strip()
        if not user_input:
            break
        history.append(HumanMessage(user_input))
        response = model.invoke(history)
        history.append(AIMessage(response.content))
        print(f"  AI  : {response.content}\n")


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
            run_invoke(model)
        elif choice == "2":
            run_stream(model)
        elif choice == "3":
            run_batch(model)
        elif choice == "4":
            run_system_message(model)
        elif choice == "5":
            run_multiturn(model)
        else:
            print("  잘못된 입력입니다. 0~5 사이 숫자를 입력하세요.")

        input("\n  [ Enter ] 메뉴로 돌아가기")


if __name__ == "__main__":
    main()
