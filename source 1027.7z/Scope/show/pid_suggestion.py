"""Validate a local LLM proposal before it is shown in the Scope editor.

The capture feedback's ``pid`` field contains measured DSP gains, not advice.
Only an explicit ``suggested_pid`` object is accepted as a proposal.
"""

import json
import math
import re


AXES = ("x1", "y1", "x2", "y2")
TERMS = ("P", "I", "D")


def extract_suggested_pid_document(document):
    if isinstance(document, str):
        document = document.strip()
        try:
            document = json.loads(document)
        except json.JSONDecodeError:
            # DSH may return a code block or explanatory prose around JSON.
            blocks = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", document,
                                flags=re.IGNORECASE | re.DOTALL)
            candidates = []
            if blocks:
                for block in blocks:
                    try:
                        candidate = json.loads(block)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(candidate, dict) and "suggested_pid" in candidate:
                        candidates.append(candidate)
            else:
                decoder = json.JSONDecoder()
                for position, char in enumerate(document):
                    if char != "{":
                        continue
                    try:
                        candidate, _ = decoder.raw_decode(document[position:])
                    except json.JSONDecodeError:
                        continue
                    if isinstance(candidate, dict) and "suggested_pid" in candidate:
                        candidates.append(candidate)
            if len(candidates) != 1:
                raise ValueError("Expected exactly one suggested_pid JSON object") from None
            document = candidates[0]
    if not isinstance(document, dict) or not isinstance(document.get("suggested_pid"), dict):
        raise ValueError("JSON must contain suggested_pid; capture pid is a measured snapshot")
    return document


def parse_suggested_pid(document):
    document = extract_suggested_pid_document(document)
    proposal = document["suggested_pid"]
    result = {}
    for axis in AXES:
        row = proposal.get(axis)
        for term in TERMS:
            key = f"pid_k{term}_{axis}"
            value = row.get(f"K{term.lower()}") if isinstance(row, dict) else proposal.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"Missing numeric {key}")
            value = float(value)
            if not math.isfinite(value) or abs(value) > 3.4028235e38:
                raise ValueError(f"Invalid float32 {key}")
            result[key] = value
    return result
