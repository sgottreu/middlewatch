"""config.load and renamed keys: `briefs_dir` is now `audio_briefs_dir` (#37).

config.yaml is untracked, so a machine's copy can still use the old name. It is
carried over with a warning; both names at once refuses.
"""

import pytest

from story_pipeline import config


def _load(tmp_path, text):
    p = tmp_path / "config.yaml"
    p.write_text(text)
    return config.load(p)


def test_default_is_audio_briefs(tmp_path):
    cfg = config.load(tmp_path / "missing.yaml")
    assert cfg["audio_briefs_dir"] == "audio-briefs"
    assert "briefs_dir" not in cfg


def test_new_name(tmp_path, capsys):
    cfg = _load(tmp_path, "audio_briefs_dir: elsewhere\n")
    assert cfg["audio_briefs_dir"] == "elsewhere"
    assert "warning" not in capsys.readouterr().err


def test_old_name_is_carried_over_with_a_warning(tmp_path, capsys):
    cfg = _load(tmp_path, "briefs_dir: my-briefs\n")
    assert cfg["audio_briefs_dir"] == "my-briefs"
    assert "briefs_dir" not in cfg
    err = capsys.readouterr().err
    assert "`briefs_dir` is now `audio_briefs_dir`" in err and "my-briefs" in err


def test_both_names_refuse(tmp_path):
    with pytest.raises(RuntimeError, match="both `briefs_dir` and `audio_briefs_dir`"):
        _load(tmp_path, "briefs_dir: a\naudio_briefs_dir: b\n")


def test_old_name_reaches_the_briefs_page(tmp_path, capsys):
    from story_pipeline.review import brief_api
    cfg = _load(tmp_path, f"briefs_dir: {tmp_path / 'old'}\n")
    assert brief_api.options(cfg)["audio_briefs_dir"] == str(tmp_path / "old")
