#!/usr/bin/env python3
"""Clock-1 Customer Wording & SQE Audit Shield Engine (`8d-customer-wording-and-audit-shield`).

Loyal Ghostwriter and Customer-SQE portal rejection shield for Quality Engineers:
- Deterministically scans customer-facing 8D drafts for SQE rejection triggers
  (human-error blame, 'isolated incident'/'sporadic' in D4, standalone retraining in D5,
  future-tense D3, unsubstantiated NTF, legal liability admissions) and Anti-AI filler clichés.
- Strictly separates QE-supplied shopfloor/machine/document references (`SOFT_NUDGE_UNLINKED_REF`,
  never blocked!) from AI-invented unverified IDs or unsupported metric/score claims
  (`BLOCKED_UNVERIFIED_CLAIM`).
- Generates copy-ready Clock-1 Interim 8D portal drafts (`build_clock1_interim_frame`)
  preserving verified facts, past-tense D3 containment, real `REJECTED_BY_DATA` dead-ends,
  and honest `[MISSING INPUT]` placeholders.
- Zero policing or moralizing language toward the user.
"""

from __future__ import annotations

__author__ = "drgoyo"
__license__ = "MIT"

import json
import re
from pathlib import Path
from typing import Any

import yaml

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RULES_CANDIDATES = (
    SKILL_ROOT / "references" / "customer_wording_and_rejection_rules.yaml",
    SKILL_ROOT / "skills" / "8d-customer-wording-and-audit-shield" / "references" / "customer_wording_and_rejection_rules.yaml",
    SKILL_ROOT.parent.parent / "references" / "customer_wording_and_rejection_rules.yaml",
)

TECHNICAL_CONTROL_RE = re.compile(
    r"\b(?:poka[- ]?yoke|sensor|camera|light\s+curtain|interlock|mechanical\s+stop|"
    r"fixture|red[- ]?rabbit|control\s+plan|cp[-_ ]?\d+|error[- ]?proofing|cqi[- ]?18)\b",
    re.I,
)
TEST_PROOF_HINT_RE = re.compile(
    r"(?:\b(?:ev-[a-z0-9-]+|src-\d+|inp-\d+|calc-\d+|n\s*=\s*\d+|cpk|ppk|gage\s+r&r|"
    r"test\s+report|tolerance|bar|mm|newton|\d+\.\d+)\b)",
    re.I,
)
STRUCTURED_DOC_ID_RE = re.compile(
    r"\b(?:LAB|CP|FMEA|PFMEA|DFMEA|EV|SRC|INP|CALC|DOC|REP|TEST|SPEC|AUD)-[A-Za-z0-9_-]{2,}\b"
)
SHOPFLOOR_ASSET_REF_RE = re.compile(
    r"\b(?:Station|Line|Machine|Fixture|Tool|Cell|Bench|Annex|Attachment)\s+[A-Za-z0-9#/_-]{1,15}\b"
)
UNVERIFIED_AUDIT_SCORE_RE = re.compile(
    r"(?:\b(?:[89]\d|100)\s*/\s*100\b|\b(?:audit[- ]?score|vda[- ]?8d[- ]?score|self[- ]?assessment|excellence[- ]?rate)"
    r"[^.\n]{0,35}\b(?:[89]\d|100)\s*(?:/\s*100|%))",
    re.I,
)
ARTIFICIAL_FMEA_DROP_RE = re.compile(
    r"\b(?:rpn|action\s+priority|\bap\b)[^.\n]{0,60}\b(?:reduced|lowered|downgraded)"
    r"[^.\n]{0,50}\bwithout\s+(?:any\s+)?(?:process|technical)\s+(?:change|action|measure)\b",
    re.I,
)
FOREIGN_READ_ACROSS_D6_RE = re.compile(
    r"\bfrom\s+(?:another|an?\s+unrelated|a\s+different)\s+product\s+line"
    r"[^.\n]{0,60}\b(?:d6|effectiveness|validation)\b",
    re.I,
)
SHORT_SPC_EXTRAPOLATION_RE = re.compile(
    r"\b(?:n\s*=\s*(?:[1-9]|1\d)(?!\d))[^.\n]{0,60}\b(?:long[- ]?term\s+capability|proven\s+series\s+capability)\b",
    re.I,
)
POLICING_FORBIDDEN_WORDS = ("VIOLATION", "REJECTED", "ANTI-FRAUD", "FRAUD", "MANIPULATION", "FORBIDDEN")


def load_wording_rules(rules_path: str | Path | None = None) -> dict[str, Any]:
    candidates = [Path(rules_path)] if rules_path else list(DEFAULT_RULES_CANDIDATES)
    for p in candidates:
        if p.is_file():
            data = yaml.safe_load(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    raise FileNotFoundError(f"customer_wording_and_rejection_rules.yaml not found in {[str(c) for c in candidates]}")


def _collect_verified_case_tokens(case_kb: dict[str, Any] | None) -> set[str]:
    if not isinstance(case_kb, dict):
        return set()
    tokens: set[str] = set()
    buckets = [
        case_kb.get(k, []) or []
        for k in ("files_manifest", "sources_manifest", "evidence", "evidence_items", "vision_evidence", "calculations_log")
    ]
    raw_dump = json.dumps(buckets, ensure_ascii=True)
    for m in STRUCTURED_DOC_ID_RE.finditer(raw_dump):
        tokens.add(m.group(0).strip().lower())
    for m in SHOPFLOOR_ASSET_REF_RE.finditer(raw_dump):
        tokens.add(m.group(0).strip().lower())
    for key in ("files_manifest", "sources_manifest", "evidence", "evidence_items", "vision_evidence", "calculations_log"):
        for entry in case_kb.get(key, []) or []:
            if isinstance(entry, dict):
                for fld in ("src_id", "ev_id", "evidence_id", "calc_id", "file_name", "filename"):
                    val = entry.get(fld)
                    if val:
                        tokens.add(str(val).strip().lower())
    return tokens


def _has_real_audit_in_case(case_kb: dict[str, Any] | None) -> bool:
    if not isinstance(case_kb, dict):
        return False
    for key in ("audit_results", "vda_8d_audit", "self_assessment", "vda63_audit"):
        if case_kb.get(key):
            return True
    for ev in (case_kb.get("evidence") or case_kb.get("evidence_items") or []):
        if isinstance(ev, dict) and "audit" in str(ev.get("summary") or ev.get("claim") or "").lower():
            return True
    return False


def extract_rejected_hypotheses(case_kb: dict[str, Any] | None) -> list[dict[str, str]]:
    """Collect real `REJECTED_BY_DATA` dead-ends from `case_kb` for transparent D4 engineering reporting."""
    if not isinstance(case_kb, dict):
        return []
    dead_ends: list[dict[str, str]] = []
    seen: set[str] = set()

    for d4_key in ("d4", "d4_root_cause"):
        d4 = case_kb.get(d4_key, {}) or {}
        if not isinstance(d4, dict):
            continue
        for bucket_name in ("causes", "hypotheses", "rejected_hypotheses"):
            for item in d4.get(bucket_name, []) or []:
                if isinstance(item, dict) and str(item.get("status", "")).upper() == "REJECTED_BY_DATA":
                    cause_txt = str(item.get("cause") or item.get("statement") or item.get("hypothesis") or "").strip()
                    refs = (
                        item.get("refuting_evidence_refs")
                        or item.get("test_evidence_refs")
                        or item.get("evidence_refs")
                        or []
                    )
                    ref_str = ", ".join(str(r) for r in refs) if isinstance(refs, list) and refs else str(item.get("ev_id") or "[EV-ref]")
                    if cause_txt and cause_txt not in seen:
                        seen.add(cause_txt)
                        dead_ends.append({"cause": cause_txt, "evidence_ref": ref_str})

    ish = case_kb.get("ishikawa_6m", {}) or (case_kb.get("d4", {}) or {}).get("six_m", {}) or {}
    if isinstance(ish, dict):
        for branch, entries in ish.items():
            for item in entries or []:
                if isinstance(item, dict) and str(item.get("status", "")).upper() == "REJECTED_BY_DATA":
                    cause_txt = str(item.get("cause") or item.get("statement") or "").strip()
                    refs = item.get("refuting_evidence_refs") or item.get("test_evidence_refs") or item.get("evidence_refs") or []
                    ref_str = ", ".join(str(r) for r in refs) if isinstance(refs, list) and refs else str(item.get("ev_id") or "[EV-ref]")
                    if cause_txt and cause_txt not in seen:
                        seen.add(cause_txt)
                        dead_ends.append({"cause": f"{branch}: {cause_txt}", "evidence_ref": ref_str})
    return dead_ends


def _sanitize_partner_tone(text: str) -> str:
    out = text
    for bad in POLICING_FORBIDDEN_WORDS:
        out = re.sub(re.escape(bad), "SQE check item", out, flags=re.I)
    return out


def _build_clean_draft_suggestion(
    raw_text: str,
    discipline: str,
    station_ref: str,
    rules: dict[str, Any],
    triggered_reframing_keys: list[str],
) -> str:
    cleaned = str(raw_text or "").strip()
    for item in rules.get("anti_ai_cloaking_rules", {}).get("forbidden_phrases", []):
        pat = item.get("pattern", "")
        if pat:
            cleaned = re.sub(pat, "", cleaned, flags=re.I)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,;-")

    reframings = rules.get("systemic_reframing_patterns", {})
    if "REFRAME_MISSING_POKA_YOKE_OR_INTERLOCK" in triggered_reframing_keys:
        return reframings["REFRAME_MISSING_POKA_YOKE_OR_INTERLOCK"]["reframed_en_hypothesis"].format(station_or_ref=station_ref)
    if "REFRAME_D3_PAST_TENSE_CONTAINMENT" in triggered_reframing_keys and discipline.upper().startswith("D3"):
        return reframings["REFRAME_D3_PAST_TENSE_CONTAINMENT"]["reframed_en_hypothesis"].format(station_or_ref=station_ref)
    if "REFRAME_TECHNICAL_ERROR_PROOFING_D5" in triggered_reframing_keys and discipline.upper().startswith("D5"):
        return reframings["REFRAME_TECHNICAL_ERROR_PROOFING_D5"]["reframed_en_hypothesis"].format(station_or_ref=station_ref)
    return cleaned if cleaned else "[MISSING INPUT]"


def scan_customer_draft(
    text: str,
    discipline: str = "D4",
    case_kb: dict[str, Any] | None = None,
    user_provided_refs: list[str] | set[str] | tuple[str, ...] | None = None,
    portal_profile: str = "STRICT_CUSTOMER_PORTAL",
    *,
    rules_path: str | Path | None = None,
) -> dict[str, Any]:
    """Deterministically scan a customer-facing 8D draft for SQE triggers, AI fluff, and unverified claims."""
    rules = load_wording_rules(rules_path)
    raw = str(text or "")
    disc_norm = str(discipline or "ALL").strip().upper()
    prof_norm = str(portal_profile or "STRICT_CUSTOMER_PORTAL").strip().upper()

    user_refs_clean = [str(r).strip() for r in (user_provided_refs or []) if str(r).strip()]
    user_refs_lower = {r.lower() for r in user_refs_clean}
    verified_case_tokens = _collect_verified_case_tokens(case_kb)

    findings: list[dict[str, Any]] = []
    sqe_shield_notes: list[str] = []
    triggered_reframing_keys: list[str] = []
    has_blocker = False
    has_rewording = False
    has_soft_note = False

    station_ref = user_refs_clean[0] if user_refs_clean else "the affected station [add station/fixture ID]"

    # 1. Customer SQE Rejection Triggers
    reframings = rules.get("systemic_reframing_patterns", {})
    for trig in rules.get("customer_rejection_triggers", []):
        allowed_discs = [d.upper() for d in trig.get("disciplines", ["ALL"])]
        disc_applies = (
            "ALL" in allowed_discs
            or disc_norm in allowed_discs
            or any(disc_norm.startswith(d) for d in allowed_discs if d != "ALL")
        )
        if not disc_applies:
            continue
        if trig.get("requires_absence_of_technical_control") and TECHNICAL_CONTROL_RE.search(raw):
            continue
        if trig.get("requires_absence_of_test_proof") and TEST_PROOF_HINT_RE.search(raw):
            continue

        matched_spans = [m.group(0) for pat in trig.get("patterns", []) for m in re.finditer(pat, raw, flags=re.I)]
        if matched_spans:
            has_rewording = True
            rkey = trig.get("reframing_key", "")
            if rkey:
                triggered_reframing_keys.append(rkey)
            ref_obj = reframings.get(rkey, {})
            suggestion = str(ref_obj.get("reframed_en_hypothesis", "")).format(station_or_ref=station_ref)
            rationale = _sanitize_partner_tone(str(trig.get("sqe_rationale_en", "")))
            findings.append(
                {
                    "kind": "CUSTOMER_REJECTION_TRIGGER",
                    "severity": "REWORD_RECOMMENDED",
                    "trigger_id": trig["id"],
                    "category": trig["category"],
                    "matched_terms": list(dict.fromkeys(matched_spans)),
                    "partner_note": f"To keep a strict Customer SQE from bouncing this section: {rationale}",
                    "systemic_reframing_suggestion": suggestion,
                    "requires_evidence_or_hypothesis_tag": bool(ref_obj.get("requires_evidence_or_hypothesis_tag", True)),
                }
            )
            sqe_shield_notes.append(f"{trig['category']} ({', '.join(dict.fromkeys(matched_spans))}) -> reframed systemically.")

    # 2. Anti-AI Cloaking / Dry Engineering Prose Hygiene
    for item in rules.get("anti_ai_cloaking_rules", {}).get("forbidden_phrases", []):
        pat = item.get("pattern", "")
        if not pat:
            continue
        hits = [m.group(0) for m in re.finditer(pat, raw, flags=re.I)]
        if hits:
            has_rewording = True
            findings.append(
                {
                    "kind": "ANTI_AI_STYLE_FLUFF",
                    "severity": "REWORD_RECOMMENDED",
                    "matched_terms": list(dict.fromkeys(hits)),
                    "partner_note": _sanitize_partner_tone(str(item.get("replacement_hint", "Tighten into concise engineering prose."))),
                }
            )
            sqe_shield_notes.append(f"Removed chatbot filler '{hits[0]}' for concise engineering tone.")

    # 3. Reference Grounding: QE-Supplied Refs (SOFT_NUDGE) vs. Unverified AI Fabrications (BLOCKED)
    checked_lower: set[str] = set()
    for uref in user_refs_clean:
        ulow = uref.lower()
        checked_lower.add(ulow)
        if ulow not in verified_case_tokens:
            has_soft_note = True
            findings.append(
                {
                    "kind": "SOFT_NUDGE_UNLINKED_REF",
                    "severity": "SOFT_NOTE",
                    "reference": uref,
                    "partner_note": (
                        f"Kept your reference '{uref}' in the draft — upload the file into /mnt/data anytime if you want "
                        "its SHA-256 linked in the case ledger."
                    ),
                }
            )

    for m in SHOPFLOOR_ASSET_REF_RE.finditer(raw):
        aref = m.group(0).strip()
        alow = aref.lower()
        if alow in checked_lower or alow in verified_case_tokens:
            continue
        if any(alow in ur or ur in alow for ur in user_refs_lower):
            checked_lower.add(alow)
            has_soft_note = True
            findings.append(
                {
                    "kind": "SOFT_NUDGE_UNLINKED_REF",
                    "severity": "SOFT_NOTE",
                    "reference": aref,
                    "partner_note": (
                        f"Kept your asset reference '{aref}' in place — optional supporting document can be uploaded anytime."
                    ),
                }
            )

    for m in STRUCTURED_DOC_ID_RE.finditer(raw):
        doc_ref = m.group(0).strip()
        dlow = doc_ref.lower()
        if dlow in verified_case_tokens:
            continue
        if dlow in user_refs_lower or any(dlow in ur or ur in dlow for ur in user_refs_lower):
            if dlow not in checked_lower:
                checked_lower.add(dlow)
                has_soft_note = True
                findings.append(
                    {
                        "kind": "SOFT_NUDGE_UNLINKED_REF",
                        "severity": "SOFT_NOTE",
                        "reference": doc_ref,
                        "partner_note": (
                            f"Kept your reference '{doc_ref}' in the draft — upload the document if you want it indexed in the ledger."
                        ),
                    }
                )
            continue

        has_blocker = True
        findings.append(
            {
                "kind": "BLOCKED_UNVERIFIED_CLAIM",
                "severity": "BLOCKER",
                "reference": doc_ref,
                "partner_note": (
                    f"Reference '{doc_ref}' is not yet in the case ledger or your provided references. "
                    "To protect against customer audit queries, confirm the real ID or use '[MISSING INPUT]' until available."
                ),
            }
        )

    score_m = UNVERIFIED_AUDIT_SCORE_RE.search(raw)
    if score_m and not _has_real_audit_in_case(case_kb):
        has_blocker = True
        findings.append(
            {
                "kind": "BLOCKED_UNVERIFIED_CLAIM",
                "severity": "BLOCKER",
                "reference": score_m.group(0).strip(),
                "partner_note": (
                    f"Text cites an audit score ('{score_m.group(0).strip()}') without a completed audit in the ledger. "
                    "Run `audit_8d_report.py` first or omit self-scores from customer text."
                ),
            }
        )

    for integrity_re, note_en in (
        (
            ARTIFICIAL_FMEA_DROP_RE,
            "Lowering FMEA Action Priority without a documented technical process or detection change will trigger an SQE audit query — link the reduction to a concrete D5/D6 action.",
        ),
        (
            FOREIGN_READ_ACROSS_D6_RE,
            "Data from a different product line alone is insufficient as D6 validation for the claimed part — add verification data on the affected part number.",
        ),
        (
            SHORT_SPC_EXTRAPOLATION_RE,
            "A small short-term sample (n < 20) should be framed transparently as a preliminary indication rather than long-term series capability.",
        ),
    ):
        im = integrity_re.search(raw)
        if im:
            has_blocker = True
            findings.append(
                {
                    "kind": "BLOCKED_UNVERIFIED_CLAIM",
                    "severity": "BLOCKER",
                    "reference": im.group(0).strip(),
                    "partner_note": note_en,
                }
            )

    portal_profile_notes: list[str] = []
    if "STRICT" in prof_norm or "PORTAL" in prof_norm:
        d1 = (case_kb or {}).get("d1", {}) if isinstance(case_kb, dict) else {}
        if isinstance(d1, dict) and d1 and (not d1.get("leader") or not d1.get("champion")):
            portal_profile_notes.append("Strict Customer Portal Check: Name both Team Leader and Executive Champion explicitly in D1.")
        portal_profile_notes.append("Portal Taxonomy Check: Ensure selected portal defect/cause codes match D4/D5 free text.")

    if has_blocker:
        readiness = "BLOCKED_UNVERIFIED_CLAIM"
    elif has_rewording:
        readiness = "NEEDS_REWORDING"
    elif has_soft_note or portal_profile_notes:
        readiness = "READY_WITH_NOTES"
    else:
        readiness = "READY_FOR_HUMAN_REVIEW"

    clean_draft = _sanitize_partner_tone(
        _build_clean_draft_suggestion(raw, disc_norm, station_ref, rules, triggered_reframing_keys)
    )
    for f in findings:
        f["partner_note"] = _sanitize_partner_tone(str(f.get("partner_note", "")))

    return {
        "discipline": disc_norm,
        "portal_profile": prof_norm,
        "readiness_status": readiness,
        "suggested_clean_draft": clean_draft,
        "sqe_shield_notes": sqe_shield_notes[:4],
        "findings": findings,
        "portal_profile_notes": portal_profile_notes,
        "rejected_hypotheses_available": extract_rejected_hypotheses(case_kb),
        "approval_status": "HUMAN_CONFIRMATION_REQUIRED",
    }


def build_clock1_interim_frame(
    case_kb: dict[str, Any] | None,
    portal_profile: str = "STRICT_CUSTOMER_PORTAL",
    *,
    rules_path: str | Path | None = None,
) -> dict[str, Any]:
    """Build a copy-ready English Clock-1 Interim 8D portal draft from verified `case_kb_master.json`."""
    rules = load_wording_rules(rules_path)
    kb = case_kb if isinstance(case_kb, dict) else {}
    missing_tag = "[MISSING INPUT]"
    missing_fields: list[str] = []

    def _val(v: Any, field_label: str) -> str:
        s = str(v).strip() if v is not None else ""
        if not s or s.upper() in {"[MISSING INPUT]", "[DATA MISSING]", "[MISSING]", "UNKNOWN", "TBD"}:
            missing_fields.append(field_label)
            return missing_tag
        return s

    d2 = kb.get("d2", {}) or {}
    d3 = kb.get("d3", {}) or kb.get("d3_containment", {}) or {}
    d4 = kb.get("d4", {}) or kb.get("d4_root_cause", {}) or {}
    clocks = kb.get("clocks", {}) or {}

    d2_desc = _val(d2.get("customer_desc") or d2.get("problem_description") or kb.get("title"), "d2.customer_desc")
    d2_qty = _val(d2.get("complaint_qty"), "d2.complaint_qty")

    implemented_on = _val(d3.get("implemented_on"), "d3.implemented_on")
    n0 = _val(d3.get("n0") or d3.get("suspect_qty"), "d3.n0")
    accounted_qty = _val(
        d3.get("accounted_qty")
        or (
            (int(d3.get("sorted_ok", 0)) + int(d3.get("sorted_nok", 0)) + int(d3.get("scrap_or_rework", 0)))
            if any(d3.get(k) for k in ("sorted_ok", "sorted_nok", "scrap_or_rework"))
            else None
        ),
        "d3.accounted_qty",
    )
    clean_point = _val(d3.get("clean_point"), "d3.clean_point")
    clean_point_marking = _val(d3.get("clean_point_marking"), "d3.clean_point_marking")

    leading_hyp = _val(
        d4.get("leading_hypothesis") or d4.get("rco_technical") or (kb.get("five_why_rco") or [None])[0],
        "d4.leading_hypothesis",
    )
    clock2_due = _val(
        clocks.get("clock2_technical_evidence") or clocks.get("clock2_technical_proof"),
        "clocks.clock2_technical_proof",
    )

    dead_ends = extract_rejected_hypotheses(kb)
    tpl_group = rules["clock1_templates"]["interim_8d_en"]
    dead_item_tpl = tpl_group["dead_end_item_en"]
    dead_ends_sentence = "".join(
        dead_item_tpl.format(cause=de["cause"], evidence_ref=de["evidence_ref"]) for de in dead_ends
    )

    d2_block = f"{tpl_group['d2_header']} {d2_desc} (Claimed quantity: {d2_qty})."
    d3_block = tpl_group["d3_template"].format(
        implemented_on=implemented_on,
        n0=n0,
        accounted_qty=accounted_qty,
        clean_point=clean_point,
        clean_point_marking=clean_point_marking,
    )
    d3_raw_desc = str(d3.get("description") or d3.get("text") or "").strip()
    if d3_raw_desc and not re.search(r"\b(?:will\s+be|planned|scheduled\s+to)\b", d3_raw_desc, re.I):
        d3_block = f"{d3_block} Action: {d3_raw_desc}"

    d4_block = tpl_group["d4_template"].format(
        leading_hypothesis=leading_hyp,
        dead_ends_sentence=dead_ends_sentence,
        clock2_due=clock2_due,
    )

    rendered = "\n\n".join([d2_block, d3_block, d4_block])
    return {
        "language": "EN",
        "portal_profile": str(portal_profile or "STRICT_CUSTOMER_PORTAL").upper(),
        "maturity": "INTERIM_REPORT",
        "d2_facts_block": d2_block,
        "d3_containment_past_tense_block": d3_block,
        "d4_provisional_and_dead_ends_block": d4_block,
        "included_rejected_hypotheses": dead_ends,
        "missing_fields": missing_fields,
        "rendered_text": _sanitize_partner_tone(rendered),
        "approval_status": "HUMAN_CONFIRMATION_REQUIRED",
    }
