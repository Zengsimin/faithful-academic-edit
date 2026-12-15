"""Apply traceable academic copy edits with literal and claim-strength checks."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re


NUMBER = r"[+−-]?(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)(?:[eE][+−-]?\d+)?"
UNIT = (
    r"(?:percentage points?|percent|pp|个百分点|mmol/L|mol/L|μg/mL|µg/mL|mg/mL|mg/dL|"
    r"kg/m²|m/s|GB/s|MB/s|°[CF]|℃|kPa|MPa|GHz|MHz|kHz|Hz|mmHg|mmol|nmol|μL|µL|mL|kg|mg|μg|µg|km|cm|mm|μm|µm|nm|mV|μV|µV|mA|bps|bp|GB|MB|kB|ms|s|min|h|mol|V|A|m|g|%)"
)
AUTHOR = r"[A-ZÀ-ÖØ-Þ][^\W\d_]*(?:[-’'][^\W\d_]+)*"
AUTHOR_LIST = rf"{AUTHOR}(?:[ \t]+(?:et al\.|(?:and|&)[ \t]+{AUTHOR}))?"
AUTHOR_YEAR = rf"{AUTHOR_LIST},?[ \t]+[12]\d{{3}}[a-z]?"
ATOM_RULES = {
    "math": r"\$\$[^$]+\$\$|\$[^$\n]+\$|\\\([\s\S]+?\\\)|\\\[[\s\S]+?\\\]|\\begin\{(?:equation\*?|align\*?|gather\*?|multline\*?)\}[\s\S]*?\\end\{(?:equation\*?|align\*?|gather\*?|multline\*?)\}",
    "inline_code": r"(?P<ticks>`+)[^`\n]+(?P=ticks)",
    "tex_reference": r"\\(?:cite\w*|autoref|eqref|ref|label)(?:\[[^\]\n]*\])*\{[^}\n]*\}",
    "url_or_doi": r"(?:https?://|doi:)\S*?[^\s.;,!?\])>，。；：！？）】](?=$|[\s.;,!?\])>，。；：！？）】]+(?:\s|$))",
    "pandoc_citation": r"\[[^\]\n]*@[A-Za-z0-9][^\]\n]*\]",
    "numeric_citation": r"\[\s*\d+(?:\s*[,;–—-]\s*\d+)*\s*\]",
    "author_citation": rf"\([ \t]*{AUTHOR_YEAR}(?:[ \t]*;[ \t]*{AUTHOR_YEAR})*[ \t]*\)|{AUTHOR_LIST}[ \t]*\([12]\d{{3}}[a-z]?\)",
    "figure_reference": r"(?i:\b(?:fig(?:ure)?\.?|tables?|eq(?:uation)?\.?|appendix|sections?)[ \t]+(?:[A-Z]\.?\d+|\d+)(?:[.\-–]\d+)*(?:[A-Za-z]|\([A-Za-z]\))?)|(?:图|表|式)[ \t]*[（(]?\d+(?:[-.]\d+)*[）)]?",
    "symbol": r"(?<!\w)[α-ωΑ-Ω][₀-₉]*(?!\w)",
    "statistic": rf"(?<![a-zA-Z0-9_])[pP]\s*[<≤>≥=]\s*{NUMBER}(?![0-9]|\.\d)",
    "quantity": rf"(?<![a-zA-Z0-9_.]){NUMBER}(?:[ \t]*[-–—±][ \t]*{NUMBER})?(?:[ \t]*{UNIT})?(?![a-zA-Z0-9_]|\.\d)",
}
ATOMS = re.compile("|".join(f"(?P<{k}>{v})" for k, v in ATOM_RULES.items()))
CUE_RULES = {
    "possibility": r"\b(?:may|might|could|possibly|possible|suggest(?:s|ed)?|potentially|plausible)\b|可能|或许|提示",
    "probability": r"\b(?:likely|unlikely|probably|probable)\b|很可能|不太可能",
    "negation": r"\b(?:no|not|never|without|none|neither|nor|cannot)\b|n['’]t\b|未|并非|尚无|没有",
    "restriction": r"\b(?:only|solely|exclusively|restricted to|limited to)\b|仅|只在|限于",
    "condition": r"\b(?:if|provided that|conditional on|when)\b|如果|仅当|在.{1,24}条件下",
    "exception": r"\b(?:unless|except)\b|除非|除外",
    "lower_bound": r"\b(?:at least|no fewer than|no less than)\b|至少",
    "upper_bound": r"\b(?:at most|up to|no more than)\b|至多|不超过",
    "approximation": r"\b(?:approximately|about|roughly|around)\b|大约|约为|近似",
    "association": r"\b(?:associat(?:e|es|ed|ion|ions)|correlat(?:e|es|ed|ion|ions))\b|相关|关联",
    "causation": r"\b(?:caus(?:e|es|ed|al|ation)|led to|lead(?:s)? to|result(?:s|ed) in|attributable to)\b|导致|引起|造成",
    "certainty": r"\b(?:prove[sd]?|conclusive(?:ly)?|establish(?:es|ed)?|definite(?:ly)?)\b|证明|确凿",
    "significance": r"\b(?:significant(?:ly)?|significance)\b|显著",
    "nonsignificance": r"\b(?:non[- ]?significant(?:ly)?|insignificant(?:ly)?)\b|不显著",
    "increase": r"\b(?:higher|greater|increas(?:e|es|ed|ing)|improv(?:e|es|ed|ement))\b|提高|增加|上升",
    "decrease": r"\b(?:lower|smaller|decreas(?:e|es|ed|ing)|reduc(?:e|es|ed|tion))\b|降低|减少|下降",
    "quantifier": r"\b(?:all|every|each|some|most|few|any|always|never)\b|全部|所有|绝大多数|部分",
}
CUES = {name: re.compile(pattern, re.IGNORECASE) for name, pattern in CUE_RULES.items()}
FENCE = re.compile(r"(?m)^ {0,3}(`{3,}|~{3,})(.*)$")
BREAK = re.compile(r"((?:\r?\n[ \t]*\r?\n)(?:[ \t]*\r?\n)*)")
EDIT_KINDS = {"grammar", "syntax", "terminology", "register", "clarity", "punctuation", "format", "spelling"}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def prepare(text, case_id):
    segments = []
    parts = BREAK.split(text)
    open_fence = ""
    line = 1
    for index in range(0, len(parts), 2):
        part = parts[index]
        separator = parts[index + 1] if index + 1 < len(parts) else ""
        locked = bool(open_fence)
        for match in FENCE.finditer(part):
            mark, tail = match.groups()
            if not open_fence:
                open_fence = mark
                locked = True
            elif mark[0] == open_fence[0] and len(mark) >= len(open_fence) and not tail.strip():
                open_fence = ""
        segments.append({
            "id": f"p{index // 2 + 1:04d}", "locator": f"original line {line}",
            "source": part, "separator_after": separator, "locked": locked or not part.strip(),
        })
        line += (part + separator).count("\n")
    return {"case_id": case_id, "segments": segments}


def guards(before, after, whitespace_format=False):
    def literals(text):
        return [(match.lastgroup, re.sub(r"\s+", "", match[0]) if whitespace_format and match.lastgroup in {
            "quantity", "statistic", "figure_reference", "numeric_citation"
        } else match[0]) for match in ATOMS.finditer(text)]

    original, proposed = literals(before), literals(after)
    issues = []
    if original != proposed:
        issues.append({"kind": "protected_literal_changed", "before": original, "after": proposed})
    left = ATOMS.sub(" ", before)
    right = ATOMS.sub(" ", after)
    left_order, right_order = [], []
    cue_change = False
    for name, rule in CUES.items():
        a_hits, b_hits = list(rule.finditer(left)), list(rule.finditer(right))
        left_order.extend((m.start(), name) for m in a_hits)
        right_order.extend((m.start(), name) for m in b_hits)
        a, b = [m[0] for m in a_hits], [m[0] for m in b_hits]
        if len(a) != len(b) or (name in {"possibility", "probability", "quantifier"} and
                                  Counter(v.casefold() for v in a) != Counter(v.casefold() for v in b)):
            issues.append({"kind": "claim_cue_changed", "category": name, "before": a, "after": b})
            cue_change = True
    left_sequence = [name for _, name in sorted(left_order)]
    right_sequence = [name for _, name in sorted(right_order)]
    if not cue_change and left_sequence != right_sequence:
        issues.append({"kind": "claim_cue_order_changed", "before": left_sequence, "after": right_sequence})
    return issues


def exact_offset(text, old, start):
    if start is not None:
        if type(start) is int and start >= 0 and text[start:start + len(old)] == old:
            return start, None
        return None, "offset_does_not_match_original"
    offset = text.find(old)
    if offset < 0:
        return None, "before_not_found"
    if text.find(old, offset + 1) >= 0:
        return None, "ambiguous_before_supply_start"
    return offset, None


def term_pattern(form):
    left = r"(?<![A-Za-z0-9_])" if form[0].isascii() and form[0].isalnum() else ""
    right = r"(?![A-Za-z0-9_])" if form[-1].isascii() and form[-1].isalnum() else ""
    return re.compile(left + re.escape(form) + right)


def term_rules(glossary):
    if not isinstance(glossary, list):
        raise ValueError("glossary terms must be an array")
    registry = {}
    for entry in glossary:
        preferred = entry["preferred"]
        variants = entry["variants"]
        if not isinstance(preferred, str) or not preferred.strip() or not isinstance(variants, list):
            raise ValueError("invalid preferred term or variants")
        for form in [preferred, *variants]:
            if not isinstance(form, str) or not form.strip():
                raise ValueError("term form must be nonempty")
            if form in registry and registry[form] != preferred:
                raise ValueError(f"conflicting preferred terms for {form}")
            registry[form] = preferred
    return [(term_pattern(form), form, preferred) for form, preferred in registry.items() if form != preferred]


def apply(source, requests, glossary):
    if not source.get("case_id") or source["case_id"] != requests.get("case_id"):
        raise ValueError("source and requests must use the same case_id")
    originals = {}
    for row in source["segments"]:
        segment = row["id"]
        if not isinstance(segment, str) or not segment.strip() or segment in originals:
            raise ValueError("segment IDs must be unique nonempty text")
        if not all(isinstance(row.get(k, ""), str) for k in ("source", "separator_after")):
            raise ValueError(f"{segment}: text and separator must be strings")
        originals[segment] = row
    terms = term_rules(glossary)
    pending, candidates = [], {segment: [] for segment in originals}

    def hold(i, row, issues):
        pending.append({"request_index": i, "edit": row, "issues": issues})

    for i, row in enumerate(requests["edits"], start=1):
        segment = row.get("segment")
        if segment not in originals:
            hold(i, row, [{"kind": "unknown_segment"}])
            continue
        if originals[segment].get("locked"):
            hold(i, row, [{"kind": "locked_segment"}])
            continue
        if (not all(isinstance(row.get(k), str) for k in ("before", "after", "reason"))
                or not row["before"] or not row["reason"].strip() or row["before"] == row["after"]
                or row.get("type") not in EDIT_KINDS):
            hold(i, row, [{"kind": "invalid_edit"}])
            continue
        start, problem = exact_offset(originals[segment]["source"], row["before"], row.get("start"))
        if problem:
            hold(i, row, [{"kind": problem}])
        else:
            candidates[segment].append((start, start + len(row["before"]), i, row))

    segments, changes, terminology = [], [], []
    for segment, record in originals.items():
        original = record["source"]
        current = original
        cumulative_delta = 0
        ordered = sorted(candidates[segment], key=lambda e: (e[0], e[1], e[2]))
        last_end = -1
        for index, (start, stop, i, row) in enumerate(ordered):
            # Keep overlapping proposals for review so their order never decides which one wins.
            overlaps = start < last_end or (index + 1 < len(ordered) and ordered[index + 1][0] < stop)
            last_end = max(last_end, stop)
            if overlaps:
                hold(i, row, [{"kind": "overlapping_original_spans"}])
                continue
            a, b = start + cumulative_delta, stop + cumulative_delta
            proposed = current[:a] + row["after"] + current[b:]
            if not proposed.strip() and original.strip():
                hold(i, row, [{"kind": "empty_edited_segment"}])
                continue
            issues = guards(current, proposed, whitespace_format=(
                requests.get("permit_literal_whitespace") is True and row["type"] == "format"
            ))
            if issues:
                hold(i, row, issues)
                continue
            current = proposed
            cumulative_delta += len(row["after"]) - len(row["before"])
            changes.append({
                "segment": segment, "locator": record.get("locator"), "start": start, "end": stop,
                "before": row["before"], "after": row["after"], "type": row["type"], "reason": row["reason"],
            })
        if not record.get("locked"):
            check_text = ATOMS.sub(" ", current)
            for pattern, found, preferred in terms:
                count = len(pattern.findall(check_text))
                if count:
                    terminology.append({"segment": segment, "form": found, "preferred": preferred, "count": count})
        segments.append({
            "id": segment, "locator": record.get("locator"), "original": original, "edited": current,
            "separator_after": record.get("separator_after", ""),
        })
    polished = "".join(row["edited"] + row["separator_after"] for row in segments)
    exact_input = "".join(row["original"] + row["separator_after"] for row in segments)
    return {
        "case_id": source["case_id"], "status": "review_needed" if pending or terminology else "ready_for_semantic_review",
        "source_sha256": hashlib.sha256(exact_input.encode("utf-8")).hexdigest(),
        "changes": changes, "held": sorted(pending, key=lambda row: row["request_index"]),
        "terminology_review": terminology, "segments": segments, "polished_text": polished,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    prep = commands.add_parser("prepare")
    prep.add_argument("text")
    prep.add_argument("source")
    prep.add_argument("--case-id", required=True)
    edit = commands.add_parser("apply")
    edit.add_argument("source")
    edit.add_argument("requests")
    edit.add_argument("report")
    edit.add_argument("polished")
    edit.add_argument("--glossary")
    args = parser.parse_args()
    try:
        if args.action == "prepare":
            with Path(args.text).open(encoding="utf-8", newline="") as stream:
                plan = prepare(stream.read(), args.case_id)
            write_json(args.source, plan)
            print(json.dumps({"segments": len(plan["segments"])}))
        else:
            glossary = read_json(args.glossary)["terms"] if args.glossary else []
            result = apply(read_json(args.source), read_json(args.requests), glossary)
            write_json(args.report, result)
            with Path(args.polished).open("w", encoding="utf-8", newline="") as stream:
                stream.write(result["polished_text"])
            print(json.dumps({
                "status": result["status"], "changes": len(result["changes"]),
                "held": len(result["held"]), "terminology_review": len(result["terminology_review"]),
            }))
    except (KeyError, ValueError, TypeError, AttributeError, OSError) as error:
        parser.exit(2, f"academic-edit: {error}\n")


if __name__ == "__main__":
    main()
