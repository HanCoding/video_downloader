"""yt-dlp를 이용한 정보 조회, 화질 목록 추출, 전체/구간 다운로드."""

import os
from dataclasses import dataclass

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError, download_range_func

import i18n


@dataclass
class QualityOption:
    label: str
    format_selector: str


def _friendly_error(e: Exception) -> str:
    message = str(e)
    if "Unsupported URL" in message:
        return i18n.t("error_unsupported_url")
    if "not a valid URL" in message.lower():
        return i18n.t("error_invalid_url")
    lowered = message.lower()
    if any(k in lowered for k in ("network", "timed out", "connection", "urlopen")):
        return i18n.t("error_network")
    if "private" in lowered:
        return i18n.t("error_private_video")
    return i18n.t("error_generic", message=message)


def fetch_info(url: str) -> dict:
    """URL의 메타데이터(제목, 길이, 포맷 목록 등)를 다운로드 없이 조회한다."""
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
    }
    try:
        with YoutubeDL(ydl_opts) as ydl:
            return ydl.extract_info(url, download=False)
    except DownloadError as e:
        raise RuntimeError(_friendly_error(e)) from e
    except Exception as e:
        raise RuntimeError(_friendly_error(e)) from e


def list_quality_options(info: dict) -> list[QualityOption]:
    """info['formats']에서 화질(height) 목록을 뽑아 선택지를 만든다."""
    heights = set()
    for fmt in info.get("formats", []) or []:
        height = fmt.get("height")
        if fmt.get("vcodec") not in (None, "none") and height:
            heights.add(height)

    # vcodec^=avc1(H.264)을 우선 시도한다. 유튜브의 "최고 화질" 포맷은 보통
    # VP9/AV1인데, 프리미어 프로 등 편집 프로그램은 이 코덱들을 지원하지 않는
    # 경우가 많아 "지원하지 않는 파일 형식"으로 뜬다. H.264가 없는 화질/영상이면
    # 뒤의 fallback 선택자로 자동으로 넘어간다.
    options = [
        QualityOption(
            i18n.t("quality_best"),
            "bestvideo[vcodec^=avc1]+bestaudio[acodec^=mp4a]/bestvideo+bestaudio/best",
        )
    ]
    for height in sorted(heights, reverse=True):
        selector = (
            f"bestvideo[vcodec^=avc1][height<={height}]+bestaudio[acodec^=mp4a]"
            f"/bestvideo[height<={height}]+bestaudio/best[height<={height}]"
        )
        options.append(QualityOption(f"{height}p", selector))
    return options


def build_ydl_opts(
    dest_folder: str,
    format_selector: str,
    ffmpeg_path: str | None,
    segment: tuple[int, int] | None,
    progress_hook,
) -> dict:
    if segment:
        start, end = segment
        outtmpl = f"{dest_folder}\\%(title)s [{start}-{end}s].%(ext)s"
    else:
        outtmpl = f"{dest_folder}\\%(title)s.%(ext)s"

    opts = {
        "outtmpl": outtmpl,
        "format": format_selector,
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [progress_hook],
        # 같은 제목의 파일이 이미 있어도 yt-dlp가 "이미 다운로드됨"으로 보고
        # 건너뛰지 않고 항상 새로 받도록 강제한다. 다운로드 버튼을 누르면
        # 사용자는 언제나 실제 다운로드가 일어나길 기대하기 때문이다.
        "overwrites": True,
        # 파일 하나를 8MB 단위 조각으로 나눠 최대 8개를 동시에 요청한다.
        # 기본값(연결 1개로 처음부터 끝까지 순차 다운로드)보다 훨씬 빠르다 —
        # 4K Video Downloader 같은 다운로드 관리자들이 쓰는 멀티커넥션과 같은 원리.
        "http_chunk_size": 8 * 1024 * 1024,
        "concurrent_fragment_downloads": 8,
    }
    if ffmpeg_path:
        opts["ffmpeg_location"] = ffmpeg_path
    if segment:
        # yt-dlp Python API에서 CLI --download-sections에 대응하는 방식.
        # chapters=None: 챕터 기반이 아닌 명시적 시간 구간만 지원.
        opts["download_ranges"] = download_range_func(None, [(start, end)])
        # force_keyframes_at_cuts=True로 두면 정확한 프레임에서 자르지만,
        # 구간 전체를 ffmpeg로 재인코딩하게 되어 구간이 길면 매우 느려지고
        # 진행률(progress_hooks)도 표시되지 않는다. 기본값(False)은 가장 가까운
        # 키프레임 기준으로 스트림을 그대로 복사(-c copy)하므로 빠르고
        # 다운로드 진행률도 정상적으로 표시된다. 시작/끝이 최대 몇 초 정도
        # 어긋날 수 있는 건 감수한다.
    return opts


def estimate_segment_bytes(info: dict, format_selector: str, segment: tuple[int, int]) -> int | None:
    """구간 다운로드의 예상 용량을 대략적으로 추정한다.

    구간(--download-sections) 다운로드는 ffmpeg가 내부에서 직접 스트림을 받아오기
    때문에 yt-dlp의 progress_hooks가 완료 시점에만 호출되고 중간 진행률을 알려주지
    않는다. 대신 선택한 화질과 비슷한 포맷의 파일 크기/비트레이트를 영상 전체
    길이 대비 구간 길이 비율로 환산해 대략적인 예상 용량을 만든다. 정확하지 않을
    수 있으나 진행률 표시용으로는 충분하다.
    """
    duration = info.get("duration")
    if not duration:
        return None
    start, end = segment
    segment_duration = end - start

    target_height = None
    if "height<=" in format_selector:
        try:
            target_height = int(format_selector.split("height<=")[1].split("]")[0])
        except (ValueError, IndexError):
            target_height = None

    all_formats = info.get("formats", []) or []
    video_candidates = [f for f in all_formats if f.get("vcodec") not in (None, "none")]
    if target_height:
        matching = [f for f in video_candidates if f.get("height") == target_height]
        video_candidates = matching or video_candidates

    def _size_of(fmt: dict) -> int | None:
        size = fmt.get("filesize") or fmt.get("filesize_approx")
        if size:
            return size
        tbr = fmt.get("tbr")
        if tbr:
            return int(tbr * 1000 / 8 * duration)
        return None

    # "최고 화질(자동)"처럼 특정 height가 없으면 가장 화질이 높은(=용량이 큰)
    # 포맷을 대표값으로 쓴다. 목록 순서상 첫 항목을 그냥 쓰면 저화질/작은
    # 포맷이 걸려 용량을 크게 과소평가할 수 있기 때문이다.
    video_size = max((s for f in video_candidates if (s := _size_of(f)) is not None), default=None)

    audio_candidates = [f for f in all_formats if f.get("vcodec") in (None, "none") and f.get("acodec") not in (None, "none")]
    audio_size = max((s for f in audio_candidates if (s := _size_of(f)) is not None), default=None)

    total_bytes = (video_size or 0) + (audio_size or 0)
    if total_bytes == 0:
        return None

    return int(total_bytes * (segment_duration / duration))


def current_output_size(dest_folder: str, since_time: float) -> int:
    """dest_folder 안에서 since_time 이후 생성/갱신된 파일 중 가장 큰 크기를 반환한다.

    구간 다운로드 중인 임시 파일의 정확한 이름을 미리 알 수 없으므로,
    다운로드 시작 이후 변경된 파일을 관찰해 진행 중인 파일 크기를 추정한다.
    """
    max_size = 0
    try:
        for name in os.listdir(dest_folder):
            path = os.path.join(dest_folder, name)
            try:
                stat = os.stat(path)
            except OSError:
                continue
            if stat.st_mtime >= since_time and stat.st_size > max_size:
                max_size = stat.st_size
    except OSError:
        pass
    return max_size


def download(url: str, ydl_opts: dict) -> None:
    try:
        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
    except DownloadError as e:
        raise RuntimeError(_friendly_error(e)) from e
    except Exception as e:
        raise RuntimeError(_friendly_error(e)) from e
