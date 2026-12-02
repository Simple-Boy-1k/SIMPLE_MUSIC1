from SIMPLE_MUSIC.utils.stream.autoplay import record_played as _autoplay_record_played


def record_played(chat_id: int, vidid: str):
    try:
        _autoplay_record_played(chat_id, vidid)
    except Exception:
        pass
