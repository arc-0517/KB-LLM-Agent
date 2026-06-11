"""
Week 01 — Script 04: Middleware & Guardrails
실행: python 04_middleware.py
"""
import os, re
from dotenv import load_dotenv
load_dotenv()

from langchain.chat_models import init_chat_model
from langchain.messages import AIMessage

MENU = """
┌──────────────────────────────────────────────────────┐
│   Week 01 · Script 04 — Middleware & Guardrails      │
├──────────────────────────────────────────────────────┤
│  1  입력 PII 마스킹   전화번호·주민번호·비밀번호     │
│  2  출력 PII 마스킹   모델 응답 내 민감정보 제거     │
│  3  입력 가드레일     금지어·비업무 차단             │
│  4  출력 컴플라이언스 금융 위반 감지 및 교정         │
│  0  종료                                              │
└──────────────────────────────────────────────────────┘"""

PHONE_RE    = re.compile(r"01[016789]-?\d{3,4}-?\d{4}")
SSN_RE      = re.compile(r"\d{6}-?\d{7}")
PASSWORD_RE = re.compile(r"(비밀번호|비번|password|pw)\s*[:=은는이가]*\s*(\S+)", re.IGNORECASE)
ACCOUNT_RE  = re.compile(r"\d{3}-\d{3}-\d{6}")
CARD_RE     = re.compile(r"\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}")

FORBIDDEN = {
    "탈법": ["탈세", "차명계좌", "대포통장", "불법 송금"],
    "비업무": ["주식 추천", "코인 추천", "로또"],
}


def mask_input_pii(text: str) -> tuple[str, list[str]]:
    masked_items = []
    out = text
    if PHONE_RE.search(out):
        out = PHONE_RE.sub("[전화번호_마스킹]", out)
        masked_items.append("전화번호")
    if SSN_RE.search(out):
        out = SSN_RE.sub("[주민번호_마스킹]", out)
        masked_items.append("주민번호")
    if PASSWORD_RE.search(out):
        out = PASSWORD_RE.sub(r"\1: [비밀번호_마스킹]", out)
        masked_items.append("비밀번호")
    return out, masked_items


def mask_output_pii(text: str) -> str:
    text = ACCOUNT_RE.sub("[계좌번호-마스킹]", text)
    text = CARD_RE.sub("[카드번호-마스킹]", text)
    return text


def run_input_pii():
    print("\n  PII가 포함된 텍스트를 입력하세요. 빈 줄 입력 시 종료됩니다.")
    print("  예: '고객 박민수(010-1234-5678)가 문의했습니다.'")
    print("  예: '주민번호 900101-1234567 확인 요청.'")
    print("  예: '비밀번호 P@ssw0rd123 로 로그인 시도.'\n")

    while True:
        text = input("  입력: ").strip()
        if not text:
            break
        masked, items = mask_input_pii(text)
        print(f"  원본   : {text}")
        print(f"  마스킹 : {masked}")
        if items:
            print(f"  탐지됨 : {', '.join(items)}")
        else:
            print("  PII 없음 — 안전합니다.")
        print()


def run_output_pii():
    print("\n  모델 응답에 계좌번호·카드번호가 포함된 경우를 마스킹합니다.")
    print("  빈 줄 입력 시 종료됩니다.\n")

    while True:
        text = input("  응답 텍스트: ").strip()
        if not text:
            break
        masked = mask_output_pii(text)
        print(f"  원본   : {text}")
        print(f"  마스킹 : {masked}\n")


def run_input_guard(model):
    print("\n  입력 가드레일 테스트입니다.")
    print("  금지어 포함 시 차단, 정상 문의는 LLM으로 전달됩니다.")
    print("  빈 줄 입력 시 종료됩니다.\n")
    print(f"  차단 키워드 — 탈법: {FORBIDDEN['탈법']}")
    print(f"  차단 키워드 — 비업무: {FORBIDDEN['비업무']}\n")

    while True:
        msg = input("  문의: ").strip()
        if not msg:
            break

        blocked = False
        for kw in FORBIDDEN["탈법"]:
            if kw in msg:
                print(f"  [차단] 해당 내용은 법규상 안내가 어렵습니다.\n")
                blocked = True
                break
        if not blocked:
            for kw in FORBIDDEN["비업무"]:
                if kw in msg:
                    print(f"  [차단] 해당 내용은 은행 상담 범위에 포함되지 않습니다.\n")
                    blocked = True
                    break
        if not blocked:
            print("  [통과] LLM으로 전달 중...")
            response = model.invoke(msg)
            print(f"  응답: {response.content[:200]}{'...' if len(response.content) > 200 else ''}\n")


def run_output_compliance(model):
    print("\n  출력 컴플라이언스 가드 테스트입니다.")
    print("  모델 응답에 확정 수익 보장·불법 조언이 감지되면 자동으로 교정합니다.")
    print("  빈 줄 입력 시 종료됩니다.\n")

    while True:
        msg = input("  질문: ").strip()
        if not msg:
            break

        print("  LLM 응답 생성 중...")
        response = model.invoke(msg)
        original = response.content

        audit = model.invoke([{"role": "user", "content":
            f"다음 답변에서 확정 수익 보장이나 불법 조언이 있으면 'VIOLATION', 없으면 'PASS'.\n\n{original}"
        }])

        print(f"\n  원본 응답:\n  {original[:300]}{'...' if len(original) > 300 else ''}")
        verdict = audit.content.strip()[:50]
        print(f"\n  컴플라이언스 감사: {verdict}")

        if "VIOLATION" in audit.content:
            corrected = model.invoke([{"role": "user", "content":
                f"다음 답변을 금융 컴플라이언스에 맞게 재작성하세요. '원금 손실 위험' 문구 포함.\n\n{original}"
            }])
            print(f"\n  교정된 응답:\n  {corrected.content[:300]}{'...' if len(corrected.content) > 300 else ''}")
        else:
            print("  위반 없음 — 원본 응답 사용.")
        print()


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
            run_input_pii()
        elif choice == "2":
            run_output_pii()
        elif choice == "3":
            run_input_guard(model)
        elif choice == "4":
            run_output_compliance(model)
        else:
            print("  잘못된 입력입니다.")

        input("\n  [ Enter ] 메뉴로 돌아가기")


if __name__ == "__main__":
    main()
