from donner_dexed_router.cartridges import find_cartridges


def test_finds_and_sorts_syx_files_including_nested(tmp_path):
    (tmp_path / "B.syx").write_bytes(b"")
    (tmp_path / "SynprezFM").mkdir()
    (tmp_path / "SynprezFM" / "SynprezFM_01.syx").write_bytes(b"")
    (tmp_path / "A.syx").write_bytes(b"")
    (tmp_path / "ignored.txt").write_bytes(b"")

    result = find_cartridges(tmp_path)

    assert [path.relative_to(tmp_path).as_posix() for path in result] == [
        "A.syx",
        "B.syx",
        "SynprezFM/SynprezFM_01.syx",
    ]


def test_missing_directory_returns_empty_list(tmp_path):
    assert find_cartridges(tmp_path / "does-not-exist") == []
