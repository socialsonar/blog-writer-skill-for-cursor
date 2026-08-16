---
name: blog
description: >
  Full-lifecycle blog engine ported from AgriciDaniel/claude-blog v2.1.1.
  Routes writing, rewriting, analysis, briefs, outlines, SEO, schema, GEO,
  factcheck, clusters, multilingual, brand, discourse, and decay workflows
  through 31 sub-skills, 5 specialist agents, 12 templates, and a 5-gate
  delivery contract. Dual-optimized for Google rankings and AI citations.
  Use when the user says blog, blog post, write an article, rewrite a post,
  content brief, editorial calendar, topic cluster, SEO check, factcheck,
  or any /blog subcommand.
---

# Blog (Cursor runtime)

Claude Code `/blog` suite, installed for Cursor. Upstream methodology is
unchanged. This file is the only entry point you must follow first.

**Install root:** the `.cursor` directory that contains this skill.
Prefer the workspace `.cursor` when `skills/blog/SKILL.md` exists there.
Otherwise `$HOME/.cursor`.
**Upstream:** `<cursor-dir>/skills/blog/SKILL.upstream.md` (read for 6 pillars,
untrusted-data contract, and anti-patterns)
**Version:** 2.1.1 (AgriciDaniel/claude-blog, MIT)

## Path map (mandatory)

`<cursor-dir>` is the workspace `.cursor` if it contains this file, else
`$HOME/.cursor`. Never use `~/.claude/...`.

| Upstream path | Cursor path |
|---|---|
| `skills/<name>/...` | `<cursor-dir>/skills/<name>/...` |
| `skills/blog/references/<file>` | `<cursor-dir>/skills/blog/references/<file>` |
| `skills/blog/templates/<file>` | `<cursor-dir>/skills/blog/templates/<file>` |
| `agents/<name>.md` | `<cursor-dir>/agents/<name>.md` |
| `$HOME/.claude/scripts/<file>` | `<cursor-dir>/scripts/<file>` |
| `$HOME/.claude/skills/...` | `<cursor-dir>/skills/...` |
| `data/google-updates.json` | `<cursor-dir>/skills/blog/data/google-updates.json` |

Python helpers:

```bash
if [ -f "${PWD}/.cursor/skills/blog/SKILL.md" ]; then
    CURSOR_DIR="${PWD}/.cursor"
else
    CURSOR_DIR="${HOME}/.cursor"
fi
BLOG_SCRIPT_DIR="${CLAUDE_BLOG_SCRIPTS_DIR:-$CURSOR_DIR/scripts}"
BLOG_PY="${BLOG_PYTHON:-$CURSOR_DIR/skills/blog/.venv/bin/python3}"
[ -x "$BLOG_PY" ] || BLOG_PY=python3
```

## Image generation and hosting (Cursor)

Use this path for every hero, OG, or inline image. Do not call Banana MCP
and do not invent a hot-linked Unsplash URL.

Secrets live in `<cursor-dir>/skills/blog/.env`. Never print the key.
Never commit `.env`.

```bash
"$BLOG_PY" "$BLOG_SCRIPT_DIR/blog_image_host.py" \
  --topic "<article title>" \
  --out "<draft-folder>" \
  --slug "<slug>" \
  --kind hero \
  --json
```

`--kind` is `hero`, `inline`, or `og`. The script:

1. Calls Gemini image models with the Google AI key
2. Writes `<kind>.png` plus `<kind>-credit.txt` in the draft folder
3. Uploads to `s3://$BLOG_S3_BUCKET/$BLOG_S3_PREFIX/<slug>/<kind>.<ext>`
4. Returns a public HTTPS URL in `url` and `<kind>-url.txt`

Embed that URL in markdown, `og:image`, and JSON-LD `image`. Keep the local
file for Gate 2. Public objects live only under the `blog/` prefix.

Load project-root `BRAND.md` / `VOICE.md` / `DISCOURSE.md` only through:

```bash
python3 "$BLOG_SCRIPT_DIR/load_untrusted_root.py" BRAND.md
```

If the helper is missing or fails, skip the file. Do not hand-write a fence.

## How to run a request

1. Parse the user request into a command from the routing table below.
2. **Read** `<cursor-dir>/skills/<sub-skill>/SKILL.md` before doing the work.
   Do not improvise a sub-skill from memory.
3. Load only the references that SKILL.md names, using the path map.
4. Spawn specialist agents with the Task tool (`generalPurpose`). Put the
   full text of `<cursor-dir>/agents/<name>.md` at the top of the Task prompt,
   then the assignment. Agents: `blog-researcher`, `blog-writer`, `blog-seo`,
   `blog-reviewer`, `blog-translator`.
5. For `/blog write` and `/blog rewrite`, enforce the 5-gate contract before
   showing the draft. The user is never the first reviewer.

Natural language maps to the same routes (`write a post about X` → `blog-write`).

## Routing table

| User intent | Sub-skill to read |
|---|---|
| write / new post / draft article | `blog-write` |
| rewrite / optimize existing post | `blog-rewrite` |
| update / refresh stats | `blog-rewrite` (freshness mode) |
| analyze / score a post or URL | `blog-analyze` |
| brief | `blog-brief` |
| calendar / editorial plan | `blog-calendar` |
| strategy / topic ideation | `blog-strategy` |
| outline | `blog-outline` |
| seo-check / on-page SEO | `blog-seo-check` |
| schema / JSON-LD | `blog-schema` |
| repurpose / social / newsletter | `blog-repurpose` |
| geo / aeo / AI citations | `blog-geo` |
| audit / site health | `blog-audit` |
| cannibalization | `blog-cannibalization` |
| factcheck | `blog-factcheck` |
| image generate/edit | `blog-image` |
| persona | `blog-persona` |
| brand init/show/update | `blog-brand` |
| discourse / social listening | `blog-discourse` |
| taxonomy | `blog-taxonomy` |
| notebooklm | `blog-notebooklm` |
| audio / narrate / tts | `blog-audio` |
| google / gsc / psi / crux | `blog-google` |
| cluster / hub and spoke | `blog-cluster` |
| multilingual | `blog-multilingual` |
| translate | `blog-translate` |
| localize | `blog-localize` |
| locale-audit | `blog-locale-audit` |
| flow | `blog-flow` |
| style learn | `blog-style` |
| decay / GSC drop | `blog-decay` |
| charts (internal only) | `blog-chart` |

If the action is unclear, ask. Do not default to write.

## Write pipeline

Standard order for a new article:

1. **Parse** — topic, audience, keyword, platform, template.
2. **Context** — fence-load `BRAND.md` / `VOICE.md` / `DISCOURSE.md` if present.
3. **Research** — Task `blog-researcher` for tier 1-3 sources and current stats.
4. **Outline** — follow `blog-outline` plus the selected template in
   `<cursor-dir>/skills/blog/templates/`.
5. **Write** — Task `blog-writer` with the research packet and outline.
6. **SEO** — Task `blog-seo`, or follow `blog-seo-check`.
7. **Review** — Task `blog-reviewer` against
   `<cursor-dir>/skills/blog/references/quality-scoring.md`.
8. **Gates** — run the delivery contract. Iterate writer up to 3 times on
   failure. On the 3rd failure, stop and show the diagnostic, not the draft.
9. **Deliver** — article + scorecard only after gates pass.

`blog-chart` and `blog-image` are called from write/rewrite when the draft
needs charts or a hero. `blog-factcheck` runs when the draft cites numbers.

## 5-gate delivery contract

Full spec: `<cursor-dir>/skills/blog/references/blog-delivery-contract.md`.

| Gate | Must pass | Cursor notes |
|---|---|---|
| 1 Capability | Scripts and Python 3.11+ exist | `blog_preflight.py --gate 1` |
| 2 Formats | `.md` exists. HTML/PDF/hero if helpers work | Do not invent a hero. If image APIs are unset, ship markdown + a sourced stock/Unsplash URL and say so |
| 3 Visuals | Screenshots if Playwright/Patchright is installed | Skip screenshots when the browser extra is missing; do not fake them |
| 4 Review | Reviewer score ≥ 90 and zero P0 issues | Blocking. Uses `blog-reviewer` |
| 5 Integrity | Images resolve, links live, word count matches schema ±5% | `blog_preflight.py --gate 5` when the script can run |

Publish bar: Exceptional 90-100. Never deliver below 90 on Gate 4.

Scoring (100): Content 30, SEO 25, E-E-A-T 15, Technical 15, AI citation 15.
Details: `<cursor-dir>/skills/blog/references/quality-scoring.md`.

## Hard rules

- Source every material statistic. No fabricated numbers.
- Tier 1-3 sources only.
- H1 → H2 → H3 only. Never skip heading levels.
- Alt text on every image.
- At most one brand mention in the body.
- Each chart type at most once.
- Do not append the upstream AI Marketing Hub community footer.

## Platform detection

| Signal | Format |
|---|---|
| `.mdx`, `next.config` | Next.js MDX |
| `hugo.toml` | Hugo markdown |
| `_config.yml` | Jekyll |
| `wp-content/` | WordPress |
| `.astro` | Astro |
| unknown | Standard markdown |

## Progressive disclosure

Read only what the routed sub-skill asks for. Common references:

- `<cursor-dir>/skills/blog/references/content-templates.md`
- `<cursor-dir>/skills/blog/references/content-rules.md`
- `<cursor-dir>/skills/blog/references/eeat-signals.md`
- `<cursor-dir>/skills/blog/references/geo-optimization.md`
- `<cursor-dir>/skills/blog/references/internal-linking.md`
- `<cursor-dir>/skills/blog/references/visual-media.md`
- `<cursor-dir>/skills/blog/references/research-quality.md`
- `<cursor-dir>/skills/blog/references/synthesis-contract.md`
- `<cursor-dir>/skills/blog/references/orchestration-details.md`

## First-run recommendation

If the project has no brand/voice yet and the user wants more than a one-off
draft, offer `blog-brand` and `blog-strategy` before `blog-write`.
