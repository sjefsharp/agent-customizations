# Verifying ArchiMate Normative Rules Against the Authoritative Specification

How to close a spec-version gap, validate/update normative rules, or reconcile the machine-readable rules (`references/derivation.json`, `references/relationship_tables.json`) against the authoritative PDF. Load when the authoritative spec text is locally available or a PDF is supplied.

## When to load
- Closing a 3.x→(3.y) spec gap or updating derivation/restriction rules to a new spec version.
- Reconciling machine-readable rules against an authoritative spec PDF.
- Adding deterministic tests for a changed or added rule.

## Procedure (in order)
1. **Verify the PDF identity.** `pdfinfo <pdf>` → confirm standard number, version, publication/update date, page count; record the actual absolute path. Printed page numbers may differ from PDF page indices.
2. **Extract text.** `pdftotext -layout <pdf> <scratch>/spec.txt`. Image-only or graphical pages may yield no text or misaligned text (see the B.5 decision point).
3. **Locate sections by stable anchors.** e.g. `grep -nE "^B\.[1-6]|^E\.3|^C\.[12]\.[0-9]+"`, then read the target ranges. Read normative text; inspect graphical tables where text is insufficient.
4. **Verify the rules against the authoritative text.** Compare valid derivations (B.2), potential derivations (B.3 — including any NEW grouping rule), and restrictions (B.4). Record what is NEW or CHANGED vs the prior version; do not assume a rule is unchanged — confirm it.
5. **Update the machine-readable rules** (`references/derivation.json`): add the new PDR entry; replace restrictions with the authoritative list; update `spec` and `normative_verification_status` to reflect verification. Keep all other fields intact (valid derivations, domains, letter codes, grouping exemption).
6. **Add targeted deterministic tests** (`scripts/verify_suite.py`): add DERIVATION entries keyed by rule ID (the suite looks IDs up in the valid/potential sets); include the new rule and prohibitions reflecting the new restrictions. Re-run and confirm all pass. Add tests ONLY for changed/new rules; do not re-run unaffected tests.
7. **Update provenance/docs**: skill header/version-selection block; `references/version_differences.md` (Known Gaps, E.3 changes, Source Traceability); matrix metadata if the matrix changed. Keep 3.1 historical and the target version normative; never silently combine incompatible rules.

## Decision point: the B.5 relationship matrix
**First try PyMuPDF `page.find_tables()`** on grid-detectable pages. It returns clean cell grids (verified on C226 pp. 168 Business 63×8, 172 Technology 63×8, 175 Other/Grouping 11×6). Pages with no detectable grid borders (e.g., C226 pp. 166-171) return empty from `find_tables` even though matrix text is present — do not conclude the page is empty; fall back to text extraction or OCR with column-alignment validation (render pages to PNG via `pdftoppm`, OCR via tesseract).

If the matrix is graphical and text extraction is misaligned or case-ambiguous (r/R, N/n, O/o; cell-column alignment uncertain): do NOT blind-parse misaligned text into structured matrix data — that risks corrupting entries.

**Verify orientation before trusting any cell mapping:** the B.5 matrix is TRANSPOSED relative to a naive reading — the header `From → ↓ To` means From/source is horizontal (the column headers, cols 2–7) and To/target is vertical (column 1 row-labels). Confirm empirically: compare extracted normative pairs against the implementation matrix in BOTH orientations (col1=From vs col1=To); the orientation with near-100% match is correct. Cross-check against the normative Assignment definition (C226 §5.1.3): assignment always points from active structure to behavior, so the cell at row=BusinessProcess (To), column=BusinessRole (From) = `BusinessRole → BusinessProcess` should contain `i` (assignment). Character extraction being correct (letters read exactly from cells) does NOT mean semantic cell mapping is correct — OCR agreement establishes extraction, not source/target orientation.

Match element names case-insensitively (e.g., normative `CourseofAction` vs implementation `CourseOfAction`); casing-only pairs are normalization artifacts, not content differences.

Validate any OCR/parse (column alignment + letter decoding), or document the limitation and retain the direct verified export of official `relationships.xml` v3.2 rather than corrupting it with guessed cells. Full extracted results and the corrected-orientation reconciliation (720/720 exact under the transposed orientation, 0 genuine content differences; pp. 166-171 text-only pages partial) are in `references/b5_reconciliation.json`.

## Guardrails
- Change only what the correction affects; reuse existing verified evidence; do not regenerate untouched outputs.
- Label each claim with what was actually proven: implementation-derived ≠ independent normative verification; a passing subset ≠ complete coverage.
- The applicable version governs; never silently combine incompatible rules from different versions.
