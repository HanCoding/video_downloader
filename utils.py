"""시간 문자열 파싱, 크기 표시 등 GUI/다운로더가 공통으로 쓰는 보조 함수."""

import i18n


def parse_time_to_seconds(text: str) -> int:
    """'90', 'mm:ss', 'hh:mm:ss' 형식을 받아 총 초(int)로 변환한다.

    형식이 잘못되면 ValueError를 발생시킨다.
    """
    text = text.strip()
    if not text:
        raise ValueError(i18n.t("error_time_empty"))

    parts = text.split(":")
    if len(parts) > 3:
        raise ValueError(i18n.t("error_time_format", text=text))

    try:
        numbers = [int(p) for p in parts]
    except ValueError:
        raise ValueError(i18n.t("error_time_format", text=text))

    for n in numbers:
        if n < 0:
            raise ValueError(i18n.t("error_time_negative", text=text))

    # 콜론 없이 숫자만 주어지면 총 초(seconds)로 취급한다 (예: "90" -> 90초).
    if len(numbers) == 1:
        return numbers[0]

    while len(numbers) < 3:
        numbers.insert(0, 0)

    hours, minutes, seconds = numbers
    if minutes >= 60 or seconds >= 60:
        raise ValueError(i18n.t("error_time_range", text=text))

    return hours * 3600 + minutes * 60 + seconds


def format_seconds(total: int) -> str:
    """초(int)를 'hh:mm:ss' 형식 문자열로 변환한다."""
    total = int(total)
    hours, remainder = divmod(total, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def human_size(num_bytes) -> str:
    """바이트 수를 'MB'/'GB' 등 사람이 읽기 쉬운 문자열로 변환한다."""
    if num_bytes is None:
        return i18n.t("unknown_size")

    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} PB"
