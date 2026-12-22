# Section Split

## When a section moves to its own page

**MUST** move a README section to its own page under `docs/` when either condition is met:

1. **Length** — including it in the README would push the body past its archetype section budget (`archetypes.md` → "Section budget"), or make the README hard to scan.
2. **Subset relevance** — the material is relevant only in a subset of uses (per-platform guides, extended worked examples, documented APIs only some users touch).

If the material is short and always relevant, it belongs in the README body, not `docs/`.

## How the page is built

1. **MUST** create `docs/<topic>.md` with the full section content.
2. In the README, **MUST** keep a short summary (one to three sentences) and a link to the page.
3. **MUST** preserve the section's place in the standard order; the link stands in for the full content.
4. **MUST** present the page content in the conversation together with the README draft (Phase 5 Step 1).
5. **MUST** write the page in the same Phase 5 Step 3 confirmation as the README.

## What the README keeps

The README keeps the section heading, a one-line summary, and the link. The detailed content lives in `docs/`.