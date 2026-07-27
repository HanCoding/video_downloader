"""ffmpeg/ffprobe 실행 파일 경로를 자동으로 확보한다.

확보 우선순위:
  1. 앱과 함께 동봉된 bin\\ffmpeg.exe (PyInstaller로 패키징했을 때 인터넷 없이도 바로 동작)
  2. static_ffmpeg 패키지 (개발 중 소스로 실행할 때, 최초 실행 시 자동 다운로드)
  3. 시스템 PATH에 이미 설치된 ffmpeg
  4. None (호출 쪽에서 구간 다운로드/병합 기능을 비활성화하고 안내해야 함)
"""

import os
import shutil
import sys


def _bundled_bin_dir() -> str | None:
    # PyInstaller onefile로 패키징되면 --add-data로 동봉한 파일은 실행 시점에
    # sys._MEIPASS 임시 폴더에 풀린다. 소스로 바로 실행할 때는 이 파일(ffmpeg_setup.py)
    # 옆의 bin 폴더를 그대로 쓴다.
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_dir = sys._MEIPASS
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))

    candidate = os.path.join(base_dir, "bin", "ffmpeg.exe")
    if os.path.isfile(candidate):
        return os.path.dirname(candidate)
    return None


def _add_to_path(directory: str) -> None:
    # yt-dlp는 ffmpeg_location 옵션과는 별개로, 구간(--download-sections) 다운로드
    # 가능 여부를 검사할 때 PATH에서 ffmpeg를 직접 찾는 내부 체크를 한다. ffmpeg_location만
    # 넘기고 PATH에는 안 넣으면 "ffmpeg is not installed"로 오탐되어 구간 다운로드가
    # 거부되므로, 경로를 찾을 때마다 PATH 맨 앞에도 등록해 둔다.
    if directory not in os.environ["PATH"].split(os.pathsep):
        os.environ["PATH"] = os.pathsep.join([directory, os.environ["PATH"]])


def get_ffmpeg_path() -> str | None:
    bundled = _bundled_bin_dir()
    if bundled:
        _add_to_path(bundled)
        return bundled

    try:
        import static_ffmpeg

        # add_paths()는 최초 실행 시 정적 바이너리를 다운로드하고
        # 그 디렉터리를 os.environ["PATH"] 맨 앞에 추가해 준다 (반환값은 bool).
        static_ffmpeg.add_paths()
    except Exception:
        pass

    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return os.path.dirname(system_ffmpeg)

    return None
