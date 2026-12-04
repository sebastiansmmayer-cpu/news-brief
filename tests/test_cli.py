import json

import brief


def test_show_prints_original_fields(tmp_path, monkeypatch, capsys):
    f = tmp_path / "gather.tmp.json"
    f.write_text(json.dumps({"3": {"title": "T", "url": "https://u", "source": "S", "published": "p",
                                   "snippet": "long", "id": 3}}), encoding="utf-8")
    monkeypatch.setattr(brief, "GATHER_OUT", f)
    assert brief.main(["show", "3"]) == 0
    out = json.loads(capsys.readouterr().out.strip())
    assert out == {"id": 3, "orig_title": "T", "orig_url": "https://u", "source": "S", "published": "p"}
