import json

import pytest

from threadstudio.spoken_pack import apply_pack, normalize, parse_pack

PACK = {
    "type": "tool_thred_spoken_pack", "version": 1,
    "posts": [{
        "url": "https://www.threads.com/@user/post/AbC123",
        "comments": [
            {"author": "user", "original": "Bài gốc hay quá mn", "spoken": "Bài gốc hay quá mọi người"},
            {"author": "a", "original": "Chuẩn vl!", "spoken": "Chuẩn vờ lờ!"},
            {"author": "img", "post_index": 0, "spoken": "Nội dung trong ảnh của bài gốc"},
        ],
    }],
}
URL = "https://www.threads.com/@user/post/AbC123"


def test_parse_pack_keys_by_canonical_url_and_normalized_text():
    parsed = parse_pack(json.dumps(PACK))
    assert list(parsed) == [URL]
    assert parsed[URL]["by_text"][normalize("Bài gốc hay quá mn")] == "Bài gốc hay quá mọi người"
    assert parsed[URL]["by_index"][0] == "Nội dung trong ảnh của bài gốc"


def test_parse_pack_rejects_garbage():
    with pytest.raises(ValueError):
        parse_pack("not json")
    with pytest.raises(ValueError):
        parse_pack(json.dumps({"posts": []}))
    with pytest.raises(ValueError):
        parse_pack(json.dumps({"posts": [{"url": "https://www.threads.com/@u/post/X",
                                          "comments": [{"original": "a"}]}]}))


def test_apply_pack_sets_spoken_only_on_matches():
    parsed = parse_pack(json.dumps(PACK))
    data = {"posts": [
        {"username": "user", "text": "Bài gốc hay quá mn"},
        {"username": "a", "text": "Chuẩn vl!"},
        {"username": "b", "text": "Không có trong pack"},
    ]}
    assert apply_pack(data, parsed[URL]) == 2
    assert data["posts"][0]["spoken"] == "Nội dung trong ảnh của bài gốc"  # by_index wins
    assert data["posts"][1]["spoken"] == "Chuẩn vờ lờ!"
    assert "spoken" not in data["posts"][2]


def test_apply_pack_tolerates_punctuation_and_case_drift():
    parsed = parse_pack(json.dumps(PACK))
    data = {"posts": [{"username": "a", "text": "chuẩn VL"}]}
    assert apply_pack(data, parsed[URL]) == 1


def test_apply_pack_accepts_legacy_flat_mapping():
    data = {"posts": [{"username": "a", "text": "Chuẩn vl!"}]}
    assert apply_pack(data, {normalize("Chuẩn vl!"): "Chuẩn vờ lờ!"}) == 1
    assert data["posts"][0]["spoken"] == "Chuẩn vờ lờ!"
