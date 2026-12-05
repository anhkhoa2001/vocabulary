#!/usr/bin/env python3
"""Tạo payload /api/sync một lần từ dữ liệu cũ trên GitHub.

  python3 scripts/build_backfill.py data/oracle-essentials.json mistakes.json > backfill.json
  python3 scripts/review_api.py sync backfill.json
"""
import json
import re
import sys


def section_of(src):
    # "Ch.1 - Introducing Oracle" -> "Ch.1 Introducing Oracle"
    return re.sub(r"\s+-\s+", " ", src or "").strip() or None


def family_line(f):
    parts = [f["word"]]
    if f.get("pos"):
        parts.append(f"({f['pos']})")
    if f.get("ipa"):
        parts.append(f["ipa"])
    s = " ".join(parts)
    if f.get("meaning"):
        s += ": " + f["meaning"]
    if f.get("note"):
        s += " — " + f["note"]
    return s


def words_payload(path):
    out = []
    for w in json.load(open(path, encoding="utf-8"))["words"]:
        item = {"lemma": w["word"], "meaning_vi": w["meaning"]}
        for k_in, k_out in (("pos", "pos"), ("ipa", "ipa")):
            if w.get(k_in):
                item[k_out] = w[k_in]
        if w.get("example"):
            ex = {"en": w["example"]}
            if w.get("example_vi"):
                ex["vi"] = w["example_vi"]
            item["examples"] = [ex]
        if w.get("family"):
            item["word_family"] = [family_line(f) for f in w["family"]]
        sec = section_of(w.get("source"))
        if sec:
            item["section"] = sec
        out.append(item)
    return out


def mistakes_payload(path):
    out = []
    for m in json.load(open(path, encoding="utf-8"))["mistakes"]:
        src = m.get("source", "")
        mm = re.match(r"(.*?),\s*passage\s+(\d+)", src)
        section, passage = (mm.group(1).strip(), mm.group(2)) if mm else (src, None)
        item = {
            "source_sentence": m["sentence"],
            "david_translation": m["yours"],
            "correct_translation": m["correct"],
            "rule": m["rule"],
            "explanation": f"Loại lỗi: {m.get('type', '?')}. Nguồn: {src}.",
            "section": section,
            "external_id": f"legacy-mistake-{m['id']}",
        }
        if passage:
            item["passage"] = passage
        out.append(item)
    return out


if __name__ == "__main__":
    payload = {"words": words_payload(sys.argv[1])}
    if len(sys.argv) > 2:
        payload["mistakes"] = mistakes_payload(sys.argv[2])
    print(json.dumps(payload, ensure_ascii=False, indent=2))
