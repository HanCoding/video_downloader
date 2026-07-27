# 영상 다운로더

유튜브 등에서 영상을 통째로 또는 원하는 구간만 잘라서 다운로드하는 개인용 데스크톱 앱.

## 실행 방법

```
.venv\Scripts\python.exe main.py
```

(최초 실행 시 ffmpeg 정적 바이너리를 자동으로 다운로드하므로 인터넷 연결이 필요합니다.)

## 파일 구성

- `main.py` — 진입점
- `app_gui.py` — CustomTkinter GUI, 스레드/큐로 다운로드 중에도 화면이 멈추지 않게 처리
- `downloader.py` — yt-dlp 연동 (정보 조회, 화질 목록, 전체/구간 다운로드)
- `ffmpeg_setup.py` — ffmpeg/ffprobe 경로 자동 확보
- `licensing.py` — 결제/라이선스 기능을 붙일 자리 (현재는 항상 무료로 잠금 해제)
- `utils.py` — 시간 문자열 파싱 등 보조 함수

## 배포용 exe 빌드

`bin\ffmpeg.exe`, `bin\ffprobe.exe`가 없다면 먼저 확보한다 (최초 1회, `.venv`에 static-ffmpeg가
이미 받아둔 바이너리를 그대로 복사하면 됨):

```
copy .venv\Lib\site-packages\static_ffmpeg\bin\win32\ffmpeg.exe bin\ffmpeg.exe
copy .venv\Lib\site-packages\static_ffmpeg\bin\win32\ffprobe.exe bin\ffprobe.exe
```

그다음 빌드:

```
.venv\Scripts\python.exe -m pip install pyinstaller
.venv\Scripts\python.exe -m PyInstaller --onefile --windowed --name "영상다운로더" --add-data "bin;bin" --collect-data customtkinter main.py
```

`dist\영상다운로더.exe` 하나로 완성. Python이 없는 PC에서도 그대로 실행되며, ffmpeg도
동봉되어 있어 인터넷 연결 없이 바로 동작한다. GitHub에 배포할 때는 이 exe를 저장소에
직접 커밋하지 말고 **Releases** 탭에 첨부파일로 올릴 것 (용량이 커서 Releases가 적합).

`bin/`, `build/`, `dist/`, `.venv/`는 `.gitignore`로 저장소에서 제외한다.

## 나중에 할 일

- 결제/라이선스: `licensing.is_pro_unlocked()`를 Lemon Squeezy 등 실제 검증 로직으로 교체
