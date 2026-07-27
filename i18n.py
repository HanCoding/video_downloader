"""다국어(한국어/영어/일본어) 문자열 관리.

app_gui.py, downloader.py, utils.py에서 화면에 보이는 모든 문구를 이 모듈의
t(key, **kwargs)를 통해 가져온다. 언어 전환은 set_language()로 즉시 반영된다.
"""

LANGUAGES = {"ko": "한국어", "en": "English", "ja": "日本語"}

_current_lang = "ko"

_STRINGS = {
    "app_title": {"ko": "영상 다운로더", "en": "Video Downloader", "ja": "動画ダウンローダー"},
    "url_placeholder": {
        "ko": "영상 URL을 입력하세요",
        "en": "Enter a video URL",
        "ja": "動画のURLを入力してください",
    },
    "fetch_button": {"ko": "정보 가져오기", "en": "Fetch Info", "ja": "情報を取得"},
    "fetch_button_loading": {"ko": "가져오는 중...", "en": "Fetching...", "ja": "取得中..."},
    "status_initial": {
        "ko": "URL을 입력하고 정보를 가져오세요.",
        "en": "Enter a URL and fetch its info.",
        "ja": "URLを入力して情報を取得してください。",
    },
    "quality_label": {"ko": "화질:", "en": "Quality:", "ja": "画質:"},
    "quality_placeholder": {
        "ko": "정보를 먼저 가져오세요",
        "en": "Fetch info first",
        "ja": "先に情報を取得してください",
    },
    "quality_best": {"ko": "최고 화질 (자동)", "en": "Best quality (auto)", "ja": "最高画質(自動)"},
    "segment_checkbox": {"ko": "구간만 다운로드", "en": "Download a segment only", "ja": "区間のみダウンロード"},
    "segment_start_label": {"ko": "시작 (예: 1:30)", "en": "Start (e.g. 1:30)", "ja": "開始 (例: 1:30)"},
    "segment_end_label": {"ko": "종료 (예: 2:00)", "en": "End (e.g. 2:00)", "ja": "終了 (例: 2:00)"},
    "browse_button": {"ko": "폴더 선택", "en": "Browse", "ja": "フォルダ選択"},
    "download_button": {"ko": "다운로드", "en": "Download", "ja": "ダウンロード"},
    "download_button_loading": {"ko": "다운로드 중...", "en": "Downloading...", "ja": "ダウンロード中..."},
    "error_title": {"ko": "입력 오류", "en": "Input Error", "ja": "入力エラー"},
    "error_generic_title": {"ko": "오류", "en": "Error", "ja": "エラー"},
    "error_url_required": {
        "ko": "URL을 입력해 주세요.",
        "en": "Please enter a URL.",
        "ja": "URLを入力してください。",
    },
    "status_fetching": {
        "ko": "정보를 가져오는 중입니다...",
        "en": "Fetching info...",
        "ja": "情報を取得しています...",
    },
    "error_fetch_first": {
        "ko": "먼저 정보를 가져와 주세요.",
        "en": "Please fetch info first.",
        "ja": "先に情報を取得してください。",
    },
    "error_invalid_folder": {
        "ko": "올바른 다운로드 폴더를 선택해 주세요.",
        "en": "Please select a valid download folder.",
        "ja": "正しいダウンロードフォルダを選択してください。",
    },
    "error_select_quality": {
        "ko": "화질을 선택해 주세요.",
        "en": "Please select a quality.",
        "ja": "画質を選択してください。",
    },
    "pro_feature_title": {"ko": "Pro 기능", "en": "Pro Feature", "ja": "Pro機能"},
    "pro_feature_message": {
        "ko": "구간 다운로드는 곧 Pro 기능으로 제공될 예정입니다.",
        "en": "Segment downloads will soon be a Pro feature.",
        "ja": "区間ダウンロードは近日Pro機能になる予定です。",
    },
    "error_start_after_end": {
        "ko": "시작 시간은 종료 시간보다 앞서야 합니다.",
        "en": "The start time must be before the end time.",
        "ja": "開始時間は終了時間より前である必要があります。",
    },
    "error_duration_exceeded": {
        "ko": "영상 길이({duration}초)를 초과했습니다.",
        "en": "Exceeds the video length ({duration}s).",
        "ja": "動画の長さ({duration}秒)を超えています。",
    },
    "ffmpeg_missing_title": {"ko": "ffmpeg 없음", "en": "ffmpeg Not Found", "ja": "ffmpegが見つかりません"},
    "ffmpeg_missing_message": {
        "ko": "ffmpeg를 찾을 수 없어 영상/음성 병합 또는 구간 자르기를 할 수 없습니다.",
        "en": "ffmpeg could not be found, so merging audio/video or cutting a segment is not possible.",
        "ja": "ffmpegが見つからないため、音声/映像の結合や区間の切り出しができません。",
    },
    "status_info_ready": {
        "ko": "정보를 가져왔습니다. 화질을 선택하고 다운로드하세요.",
        "en": "Info fetched. Select a quality and download.",
        "ja": "情報を取得しました。画質を選んでダウンロードしてください。",
    },
    "status_info_failed": {
        "ko": "정보를 가져오지 못했습니다.",
        "en": "Failed to fetch info.",
        "ja": "情報の取得に失敗しました。",
    },
    "status_segment_downloading": {
        "ko": "구간 다운로드 중...",
        "en": "Downloading segment...",
        "ja": "区間をダウンロード中..."
    },
    "status_finished_processing": {
        "ko": "다운로드 완료, 병합/후처리 중...",
        "en": "Download finished, merging/processing...",
        "ja": "ダウンロード完了、結合/処理中...",
    },
    "status_download_complete": {
        "ko": "다운로드가 완료되었습니다.",
        "en": "Download complete.",
        "ja": "ダウンロードが完了しました。",
    },
    "complete_title": {"ko": "완료", "en": "Done", "ja": "完了"},
    "status_download_failed": {
        "ko": "다운로드에 실패했습니다.",
        "en": "Download failed.",
        "ja": "ダウンロードに失敗しました。",
    },
    "segment_progress_with_percent": {
        "ko": "약 {percent:.0f}% ({size} / 약 {expected})",
        "en": "About {percent:.0f}% ({size} / about {expected})",
        "ja": "約{percent:.0f}% ({size} / 約{expected})",
    },
    "segment_progress_no_percent": {
        "ko": "{size} 받는 중...",
        "en": "Received {size}...",
        "ja": "{size} 受信中...",
    },
    "duration_suffix": {"ko": " ({duration}초)", "en": " ({duration}s)", "ja": " ({duration}秒)"},
    "unknown_size": {"ko": "알 수 없음", "en": "Unknown", "ja": "不明"},
    "error_time_empty": {
        "ko": "시간 값이 비어 있습니다.",
        "en": "The time value is empty.",
        "ja": "時間の値が空です。",
    },
    "error_time_format": {
        "ko": "시간 형식이 올바르지 않습니다: {text}",
        "en": "Invalid time format: {text}",
        "ja": "時間の形式が正しくありません: {text}",
    },
    "error_time_negative": {
        "ko": "시간 값은 0 이상이어야 합니다: {text}",
        "en": "The time value must be 0 or greater: {text}",
        "ja": "時間の値は0以上である必要があります: {text}",
    },
    "error_time_range": {
        "ko": "분/초는 0~59 사이여야 합니다: {text}",
        "en": "Minutes/seconds must be between 0 and 59: {text}",
        "ja": "分/秒は0~59の間である必要があります: {text}",
    },
    "error_unsupported_url": {
        "ko": "지원하지 않는 URL이거나 사이트입니다.",
        "en": "This URL or site is not supported.",
        "ja": "サポートされていないURLまたはサイトです。",
    },
    "error_invalid_url": {
        "ko": "올바른 URL이 아닙니다.",
        "en": "This is not a valid URL.",
        "ja": "正しいURLではありません。",
    },
    "error_network": {
        "ko": "네트워크 오류입니다. 인터넷 연결을 확인해 주세요.",
        "en": "A network error occurred. Please check your internet connection.",
        "ja": "ネットワークエラーが発生しました。インターネット接続を確認してください。",
    },
    "error_private_video": {
        "ko": "비공개 영상이라 다운로드할 수 없습니다.",
        "en": "This video is private and cannot be downloaded.",
        "ja": "非公開の動画のためダウンロードできません。",
    },
    "error_generic": {
        "ko": "오류가 발생했습니다: {message}",
        "en": "An error occurred: {message}",
        "ja": "エラーが発生しました: {message}",
    },
}


def set_language(lang: str) -> None:
    global _current_lang
    if lang in _STRINGS["app_title"]:
        _current_lang = lang


def get_language() -> str:
    return _current_lang


def t(key: str, **kwargs) -> str:
    entry = _STRINGS.get(key, {})
    text = entry.get(_current_lang) or entry.get("ko") or key
    return text.format(**kwargs) if kwargs else text
