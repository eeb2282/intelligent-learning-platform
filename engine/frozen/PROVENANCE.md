# Frozen source provenance

- Authority: MR02-C09, 2026-12-04, Executive Office 00 activation relayed by the founder/COO; D08 PRE-CODE ACCEPT likewise relayed. The referenced private chats were not independently opened:
  - https://chatgpt.com/g/g-p-6b1201e027548191969856c990a26d92/c/6b120cd5-52a0-83ea-a2c2-e91ec0e32873
  - https://chatgpt.com/g/g-p-6b1201e027548191969856c990a26d92/c/6b12227b-1734-83ea-b702-269cd1fa10c2
- Actual copied project sources: `D00_T09_MR02_Consolidated_Management_Record_v1.0.md` §7, `ILP_P001_Core_Contract_and_Gold_Delta_v1.0.md`, `D03_MR02_INT01_Closure_Delta_v1.2.md` C01–C06, Appendix A and gold. Source bytes retained; no editing/regeneration. Frozen markdown is authoritative, not the author's test translation.
- `manifest.jsonl`, `contract_overlay.md`, `gold_overlay.md`: exact extracted byte ranges, terminal LF retained. All three mandated binding hashes independently matched before implementation and each execution.
- Original and revised catalogs: 42 unique IDs each; 38 byte-identical; changed rows exactly QA-B06, QA-R01, QA-Z01, QA-Z03. Item/key versions bound per v1.2 §4.
- `historical_B01_B26.jsonl`: exact fenced JSONL contents, including terminal whitespace, extracted from Department 03 T02 technical report v1.1; 26 nonblank records, original IDs B01–B26 and original recorded statuses retained. SHA-256 `19ac28f389a6cec2c8df1572511a99d667288d177a871e8bfd9100ef3857fc25`. Historical inputs not substituted for v1.2 test inputs.
- Master Charter original unchanged: SHA-256 `21daa3bc0f7e4cd746435ed05b5437cb1fe07a820b8e7d512c6caef5d3e4416e`, matching executive baseline. The charter file is not duplicated into this source ZIP to avoid bundling family context. All five academy obligations retained; only P001 math is enabled in C. No curriculum release or learner data.

| Frozen binding | SHA-256 |
|---|---|
| Manifest | `460f78ef40742025cace9927ef28e583d6a86a7ae2e10552550e69bfef1d42d1` |
| Contract | `0e54055d8a58e2e26bac3d3acfa806856a5c22acf153502ea9699f538e4d0260` |
| Gold | `710ec140a6902d6ac5ad2d55c38ec809334e4547483b6a4a2ee660dc8d6df3bc` |

`evidence/bindings.json` includes all observed component digests. `ilp_core/spec.py::verify_frozen` checks exact extracted copies and binding equations.
