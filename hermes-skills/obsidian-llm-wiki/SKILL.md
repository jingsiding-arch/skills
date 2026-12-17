---
name: obsidian-llm-wiki
description: "Use when maintaining one or more Obsidian vaults as persistent LLM-built wikis in the Andrej Karpathy LLM Wiki pattern: ingest sources, update interlinked markdown pages, maintain index/log/schema files, answer questions with citations, and lint wiki health."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [obsidian, wiki, knowledge-base, note-taking, karpathy, markdown]
    related_skills: [obsidian]
---

# Obsidian LLM Wiki Maintenance

## Overview

Use this skill to maintain Obsidian vaults as **persistent, compounding LLM wikis** rather than one-off RAG folders. The working model follows Andrej Karpathy's “LLM Wiki” pattern:

- **Raw sources** are immutable source-of-truth materials: clips, papers, transcripts, notes, PDFs, images, exported chats, data files.
- **Wiki pages** are LLM-maintained markdown files: summaries, entity pages, concept pages, timelines, comparisons, syntheses, question-answer pages.
- **Schema / operating instructions** are local convention files such as `AGENTS.md`, `CLAUDE.md`, `.cursorrules`, or `_meta/schema.md` that define folder layout, page formats, metadata, and maintenance rules.

The human curates sources, asks questions, and gives taste/priority. The agent does the bookkeeping: reading, summarizing, linking, updating, contradiction tracking, index maintenance, and periodic health checks.

For the user, reply in Chinese by default. Keep the writing restrained and useful; avoid turning notes into overly polished essays unless the user asks for that.

## When to Use

Use this skill when the user asks to:

- Maintain, organize, lint, or evolve an Obsidian vault.
- Ingest a new article, book chapter, paper, video transcript, personal note, or saved source into a vault.
- Build or update a personal wiki, research wiki, reading wiki, project wiki, travel wiki, investment wiki, or topic-specific knowledge base.
- Create or revise vault conventions: folder layout, `AGENTS.md`, `index.md`, `log.md`, templates, frontmatter, tags, Dataview fields.
- Answer a question using an existing vault and optionally file the answer back into the wiki.
- Detect stale pages, contradictions, orphan notes, missing links, duplicate concepts, or missing source citations.

Do **not** use this skill for a quick standalone note that should not be integrated into a broader wiki. Use the simpler `obsidian` skill for basic read/search/create/edit operations.

## Core Principle: Compile Knowledge Once

Do not treat the vault as a pile of files to retrieve from every time. Treat it as a codebase of knowledge that must stay compiled:

1. Read the relevant raw source(s).
2. Extract durable claims, entities, concepts, timelines, questions, and tensions.
3. Integrate them into existing wiki pages instead of only creating a new isolated summary.
4. Update backlinks, index entries, source references, contradiction notes, and the chronological log.
5. When a query produces a useful synthesis, offer to file it as a new wiki page so the work compounds.

A good ingest may touch 5–15 pages: one source summary, several entity/concept pages, overview/synthesis pages, `index.md`, and `log.md`.

## Vault Discovery

Before editing anything, resolve the target vault concretely.

1. If the user names a vault/path, use that.
2. Else check `OBSIDIAN_VAULT_PATH` from the environment or `~/.hermes/.env` if needed.
3. If there are multiple vaults and no target is obvious, list likely vault directories and ask the user to choose.
4. Once the vault path is known, use file tools with absolute paths. Do not pass `$OBSIDIAN_VAULT_PATH` directly to file tools.

Recommended discovery commands only when needed:

```bash
python3 - <<'PY'
import os, pathlib
for key in ['OBSIDIAN_VAULT_PATH']:
    print(key, os.environ.get(key))
for base in [pathlib.Path.home()/'Documents', pathlib.Path.home()/'Desktop', pathlib.Path.home()/'Obsidian']:
    if base.exists():
        for p in base.glob('*'):
            if p.is_dir() and ((p/'.obsidian').exists() or list(p.glob('*.md'))[:1]):
                print(p)
PY
```

## Expected Vault Shape

Prefer this shape for new or newly-normalized vaults, but respect existing structure unless the user asks for restructuring.

```text
<Vault>/
  AGENTS.md                 # agent operating schema for this vault, if present
  index.md                  # content-oriented navigation catalog
  log.md                    # append-only chronological maintenance log
  _meta/
    schema.md               # detailed conventions if AGENTS.md should stay short
    templates/
  raw/                      # immutable or lightly-normalized source materials
    assets/                 # local images / attachments
  wiki/                     # LLM-maintained synthesis layer
    concepts/
    entities/
    people/
    works/
    projects/
    questions/
    sources/
    timelines/
    syntheses/
```

Many existing vaults will not look like this. Do not force migration. Instead:

- Read existing `index.md`, `README.md`, `AGENTS.md`, folder names, and recent notes.
- Infer local conventions and match them.
- If conventions are missing, propose a minimal schema before large edits.

## Per-Vault Schema (`AGENTS.md` / `_meta/schema.md`)

Every serious wiki vault should have a local schema. Create one if the user asks, or propose one if repeated maintenance is needed.

A good schema defines:

- Vault purpose and scope.
- Folder roles: raw, wiki, assets, meta, projects, etc.
- Page types and templates: source summary, entity, concept, synthesis, question, timeline.
- Frontmatter fields: `type`, `status`, `created`, `updated`, `sources`, `aliases`, `tags`, `confidence`.
- Citation style: links to source notes, file paths, page anchors, quote blocks.
- Link rules: when to create wikilinks; how to avoid overlinking.
- Update rules: what must be updated on ingest/query/lint.
- Privacy rules, especially for personal wiki vaults.

Minimal `AGENTS.md` starter:

```markdown
# Vault Operating Schema

## Purpose
This vault is a persistent LLM-maintained wiki. Raw sources are preserved; wiki pages are synthesized and kept current.

## Layers
- `raw/`: source materials. Do not rewrite except for filename normalization or metadata requested by the user.
- `wiki/`: maintained synthesis pages. Update these when new sources change the picture.
- `index.md`: content map. Update whenever pages are created or materially changed.
- `log.md`: append-only chronological maintenance log.

## Page Rules
- Prefer concise pages with clear sections over long undifferentiated summaries.
- Use `[[wikilinks]]` for durable entities, concepts, projects, works, and questions.
- Mark uncertain claims as uncertain. Do not invent facts not supported by source notes.
- Preserve contradictions instead of smoothing them away.

## Maintenance Rules
On ingest: create/update source summary, integrate into related pages, update index, append log.
On query: read index first, inspect relevant pages, answer with citations; offer to save useful synthesis.
On lint: report orphans, missing links, contradictions, stale pages, duplicate concepts, and next source ideas.
```

## Operation: Ingest a Source

Use when the user adds or points to a source and wants it integrated.

1. **Scope**
   - Identify target vault and source path/URL/text.
   - Determine whether source should be copied into `raw/` or only referenced.
   - If the source is personal/private, preserve original language and avoid unnecessary exposure in summaries.

2. **Read local context first**
   - Read `AGENTS.md` / `_meta/schema.md` if present.
   - Read `index.md` and recent `log.md` entries.
   - Search for existing pages with the source title, author, topic, key entities, and aliases.

3. **Extract**
   - Bibliographic/source metadata.
   - Main claims and supporting evidence.
   - Entities, people, organizations, works, places, dates.
   - Concepts and terms worth their own pages.
   - Questions opened by the source.
   - Contradictions or tensions with existing wiki pages.

4. **Write / update pages**
   - Create a source summary page if the vault uses source pages.
   - Update existing entity/concept/synthesis pages surgically.
   - Create new pages only for durable concepts/entities, not every passing phrase.
   - Add backlinks from new pages to source and related pages.
   - If a claim changes an existing synthesis, update the synthesis and note the source.

5. **Update navigation and log**
   - Update `index.md` with new/changed pages and one-line summaries.
   - Append `log.md` using a parseable heading:
     `## [YYYY-MM-DD] ingest | <Source Title>`
   - Include touched pages and unresolved questions in the log entry.

6. **Verify**
   - Re-open changed files or search for new links to catch broken paths.
   - Check that every important new page is reachable from `index.md` or another hub.

## Operation: Query the Wiki

Use when the user asks a question against a vault.

1. Read `index.md` first if present.
2. Search the vault for key terms, aliases, and Chinese/English variants.
3. Read the most relevant pages and their cited source summaries.
4. Answer with explicit grounding:
   - cite wikilinks and source notes;
   - distinguish established facts, interpretation, and speculation;
   - surface contradictions rather than hiding them.
5. If the answer creates durable value, ask whether to file it under `wiki/questions/` or `wiki/syntheses/`, unless the user already asked you to maintain the wiki continuously.
6. If filing, update `index.md` and append `log.md`:
   `## [YYYY-MM-DD] query | <Question>`

## Operation: Lint / Health Check

Use periodically or when the user asks to clean the vault.

Check for:

- Orphan pages with no inbound links.
- Important terms mentioned many times but lacking their own page.
- Duplicate pages or near-duplicate concepts.
- Broken wikilinks or renamed files not updated.
- Pages with stale claims contradicted by newer sources.
- Source summaries not integrated into concept/entity pages.
- Index entries missing for existing pages.
- Pages missing frontmatter required by the local schema.
- Long pages that should be split.
- Thin pages that should be merged.
- Missing citations for strong claims.

For a lint pass, produce a prioritized report first. Only make broad edits after user approval, unless the requested task explicitly includes cleanup.

## Index Rules

`index.md` is the map. Keep it useful for both human browsing and agent retrieval.

Recommended entry format:

```markdown
- [[Page Name]] — one-line description. `type: concept` `updated: YYYY-MM-DD`
```

Organize by local categories, for example:

```markdown
# Index

## Overview / Hubs
## Sources
## People
## Concepts
## Projects
## Questions
## Syntheses
## Timelines
```

Do not let `index.md` become a dumping ground. Prefer short one-line summaries and links to hub pages.

## Log Rules

`log.md` is append-only and chronological. Use parseable headings:

```markdown
## [YYYY-MM-DD] ingest | <Source Title>
## [YYYY-MM-DD] query | <Question>
## [YYYY-MM-DD] lint | <Scope>
## [YYYY-MM-DD] schema | <Change>
```

Each entry should include:

- What triggered the update.
- Files created/changed.
- Key decisions or contradictions.
- Open questions / next sources.

Do not use `log.md` as a full transcript. Keep it compact.

## Page Templates

### Source Summary

```markdown
---
type: source
status: processed
created: YYYY-MM-DD
updated: YYYY-MM-DD
author:
title:
source_path:
tags: []
---

# <Title>

## What this is

## Key claims

## Evidence / examples

## Entities and concepts

## Links into the wiki

## Tensions / contradictions

## Open questions
```

### Concept / Entity Page

```markdown
---
type: concept
status: active
created: YYYY-MM-DD
updated: YYYY-MM-DD
aliases: []
sources: []
tags: []
---

# <Concept>

## Working definition

## Why it matters

## Evidence and sources

## Related concepts

## Contradictions / uncertainty

## Open questions
```

### Synthesis Page

```markdown
---
type: synthesis
status: active
created: YYYY-MM-DD
updated: YYYY-MM-DD
sources: []
tags: []
---

# <Synthesis Title>

## Short answer

## Current synthesis

## Supporting sources

## Counterpoints / uncertainty

## What would change this view

## Related pages
```

## Personal Wiki Rules

For personal wiki vaults, be especially careful:

- Do not over-pathologize the user or turn journal fragments into clinical conclusions.
- Preserve uncertainty and context. A single diary entry is not a stable trait.
- Separate observed facts, self-reports, interpretations, and hypotheses.
- Prefer gentle, practical structure over grand theories of the self.
- Avoid making sensitive personal pages overly searchable with sensational tags.
- When updating personal pages, use language the user could comfortably reread later.

Useful personal page types:

- `people/` — important people and relationship context.
- `patterns/` — repeated behavioral or emotional patterns, with evidence and counterexamples.
- `projects/` — ongoing life/work projects.
- `questions/` — recurring questions the user is exploring.
- `timelines/` — life chronology, decisions, health, work, learning.
- `principles/` — durable preferences, values, and operating principles.

## Multi-Vault Rules

The user may have many topic-specific vaults. Keep boundaries clean.

- Never assume a source belongs in the personal wiki just because it mentions the user.
- If a source belongs to multiple vaults, either duplicate a source summary with vault-specific framing or create a brief cross-vault pointer note, depending on the user's convention.
- Do not create filesystem symlinks across vaults unless explicitly asked.
- Maintain a vault registry if the user wants it, e.g. `~/Documents/Obsidian Vault Registry.md` or a dedicated meta vault.

Suggested registry fields:

```markdown
- Vault: <name>
  Path: <absolute path>
  Scope: <what belongs here>
  Schema: <AGENTS.md / none>
  Index: <index.md / none>
  Notes: <special conventions>
```

## Editing Discipline

- Use the `obsidian` skill's filesystem-first rules: resolve absolute paths, use `search_files`, `read_file`, `write_file`, and `patch` rather than shell text hacks.
- Make surgical changes. Do not rewrite a page's voice or structure unless needed.
- Preserve user-authored notes. The LLM owns the wiki layer, not necessarily every note in the vault.
- Keep raw sources immutable. If normalization is needed, write a derived source note rather than editing the original.
- For uncertain large restructures, write a plan or lint report before editing.
- Prefer `[[wikilinks]]` for stable concepts/entities; avoid linking every common noun.
- Do not invent citations. If a claim lacks support, mark it as unsourced or ask for a source.

## Common Pitfalls

1. **Only creating a summary page.** Ingest is incomplete until the new knowledge is integrated into related pages, index, and log.

2. **Overlinking.** Too many links make pages noisy. Link durable nodes: people, works, core concepts, projects, questions, places, and named events.

3. **Flattening contradictions.** If two sources disagree, preserve the tension with dates and citations.

4. **Mixing raw and synthesis layers.** Raw source files should not be rewritten into polished essays. Put synthesis in wiki pages.

5. **Ignoring local conventions.** Always read existing schema/index/recent notes before imposing a new structure.

6. **Making personal notes too definitive.** Personal wiki pages should record patterns with humility, evidence, and counterexamples.

7. **Forgetting the log.** Without a chronological log, future agents cannot tell what changed recently.

8. **Letting `index.md` rot.** If new pages are not in the index or linked from hubs, they effectively disappear.

## Verification Checklist

Before finalizing a maintenance task:

- [ ] Target vault path was resolved explicitly.
- [ ] Local schema / `AGENTS.md` / `index.md` / recent `log.md` were checked when present.
- [ ] Raw sources were preserved.
- [ ] New or changed wiki pages have meaningful wikilinks.
- [ ] Important claims cite source notes or clearly state uncertainty.
- [ ] `index.md` reflects new/changed pages.
- [ ] `log.md` has a compact append-only entry with parseable heading.
- [ ] No broad restructuring was done without user approval.
- [ ] Final response lists changed files and any open questions.
