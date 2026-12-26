from simplibs.exception.testing._utils import collect_sources


def test_sources_are_keyed_by_relative_path_without_backups_and_caches(tmp_path):
    for relative in ("b.py", "sub/a.py", "_old/x.py", "__pycache__/y.py"):
        path = tmp_path / relative
        path.parent.mkdir(exist_ok=True)
        path.write_text("x = 1\n", encoding="utf-8-sig")

    assert list(collect_sources(tmp_path)) == ["b.py", "sub/a.py"]
