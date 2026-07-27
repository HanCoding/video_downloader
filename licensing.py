"""결제/라이선스 기능을 위한 자리(seam)만 마련해 둔 스텁 모듈.

나중에 Lemon Squeezy / Gumroad 라이선스 키 검증 API 등으로
is_pro_unlocked()의 내용을 실제 검증 로직으로 교체하면 된다.
지금은 모든 기능이 항상 잠금 해제된 상태로 동작한다.
"""


def is_pro_unlocked() -> bool:
    return True
