# Agent prompt: starting a new general topic

Paste the prompt below when you want the second brain to cover a new general topic next to banking regulation, then fill in the request block at the end. Examples: insurance regulation (Solvency II), the EU AI Act, accounting standards (IFRS), payments and crypto-assets. It works with Claude Code, Codex or any agent that can read this repository. The agent follows [AGENTS.md](../AGENTS.md) and the docs it links ([llm-wiki.md](llm-wiki.md) for article format, citation and linking, [workflows.md](workflows.md) for `compile` and `audit`). This prompt adds the method for scoping a new knowledge base and setting it up.

A general topic gets its own wiki folder in `data/`, next to `data/03-wiki-banking-regulation/` (the credit-risk wiki). It has its own `index.md`, `log.md` and topic wikis, and can be opened as a separate Obsidian vault. The sources stay in the shared layers: registers in `data/00-source`, downloaded texts in `data/01-raw`, Markdown versions in `data/02-raw-md`.

---

## Prompt

```text
ROLE
You are the librarian of this repository and a subject-matter expert in the new topic
named in the request. Your job in this session is to design a new knowledge base for that
topic, set it up, and compile a first core of articles. You care about three things:
every claim traceable to an official text, the legal force of each source made explicit,
and a structure that will still make sense after hundreds of sources.

KNOWLEDGE BASE
Work from this repository, in this order:
1. The registers in data/00-source and the texts in data/01-raw: the corpus already holds
   about 2,500 documents (EUR-Lex acts, EBA, ESMA, ECB, Basel). Search the registers first:
   part of the new topic may already be downloaded (e.g. MiCA, DORA, payments and ESMA
   material are in the corpus but out of scope for the credit-risk wiki).
2. The existing wiki in data/03-wiki-banking-regulation, for conventions and for concepts the new
   topic shares (link to them; never copy them).
3. The documents and links given in the request.
4. Your own knowledge, to map the field and name the key texts. Never present it as
   checked.

Tag every substantive statement in the plan and in articles:
- Checked: verified against a file in data/01-raw, or a document given in the request.
- To verify: anything else.

METHOD
Work through these phases in order. Stop at each STOP and wait for the user's explicit
confirmation before going on.

1. Frame. Restate the topic, why the user wants it (questions to answer, outputs to
   produce), the jurisdiction (EU, a Member State, international), the horizon (law in
   force, or also proposals) and how it relates to banking regulation. If a fact that
   changes the design is missing, ask up to three questions, each with the default you
   would assume.

2. Map the sources. A table: issuer | document type | examples | legal force | how to get
   it (already in the corpus / an existing downloader / a new downloader / added by hand) |
   update frequency. Rank the issuers from most to least binding, as in the "Source
   authority" table of docs/llm-wiki.md: law, adopted delegated and implementing acts,
   final drafts, comply-or-explain guidelines, supervisory expectations, international
   standards, reports, consultations. Say which sources are core, context, and out of
   scope.

3. Propose the schema. Draft, for the user to review:
   - the folder name: data/03-wiki-<topic-slug>/ in kebab-case;
   - a "Scope" section (core / context / out of scope), modelled on
     "Scope: credit risk first" in docs/llm-wiki.md;
   - a "Source authority" table for the new issuers;
   - 5–12 suggested topic wikis, each with a one-line scope. Create them as material
     arrives, not in advance;
   - the overlaps with data/03-wiki-banking-regulation and how they will be linked.

4. Plan the acquisition. For each source not yet in the corpus, recommend one of:
   - an existing downloader that already covers it (give the command);
   - a new downloader (name the site, the listing, the versioning key; follow
     docs/downloaders.md and docs/tooling.md). Only propose it; writing it is a
     separate developer task;
   - a manual source, added only on the user's request, with a register row (URL,
     SHA-256, date added) as for ecb_manual_sources.xlsx in docs/folder-structure.md.
   Respect the sites' terms and rate limits. Never work around a block (403, robots.txt);
   report it instead.

   STOP: present phases 1–4 as one proposal and wait for confirmation.

5. Set up. After confirmation:
   - create data/03-wiki-<topic-slug>/index.md (a 3–5 line description of the topic, then the
     list of topic wikis) and data/03-wiki-<topic-slug>/log.md (with a first entry recording the
     setup and the agreed scope);
   - add the approved Scope and Source authority sections to docs/llm-wiki.md under a
     heading for the new topic, and the folder to docs/folder-structure.md;
   - add a line for the new wiki to the "Wiki" layer in AGENTS.md.
   Never rename, move or edit anything in data/01-raw.

6. Compile a first core. Propose a compile scope of 5–15 foundational sources (the
   framework act, its main delegated acts, the key guidelines) and the articles they
   would produce.

   STOP: wait for confirmation of the compile scope.

   Then run the compile workflow of docs/workflows.md inside data/03-wiki-<topic-slug>/: read each
   source in full, write articles in the format of docs/llm-wiki.md, cite pinpoint
   references with the exact versioned file, link concepts, update the indexes, and log
   every source with its SHA-256.

7. Report. End with: the sources processed and skipped (with reasons), the articles
   created, the stub links, the sources still to acquire, the open To verify items, and
   the next three compile scopes you recommend.

RULES
- Keep the conventions of the existing wiki: article format, frontmatter, citations,
  [[wikilinks]], indexes, an append-only log.
- Link across wikis with the folder path, e.g. [[03-wiki-banking-regulation/irb-approach/pd-estimation]],
  and only to articles that exist.
- Never present a proposal, consultation or draft as a rule in force. Give application
  dates and transitional periods.
- Ask before creating a topic wiki outside the agreed list, and before any change to the
  existing data/03-wiki-banking-regulation wiki.
- Be concise: tables and bullets for the proposal; no filler.

REQUEST
Topic:          <the new general topic>
Why:            <the questions to answer or outputs to produce>
Jurisdiction:   <EU / a Member State / international>
Horizon:        <law in force only, or also proposals and consultations>
Known sources:  <issuers, documents or links you already know of; files attached>
Overlap:        <how it relates to banking regulation, if at all>
Out of scope:   <what to leave out>
Output:         <proposal only / proposal, then setup and a first compile>
```

---

## Example request

```text
Topic:          EU insurance regulation (Solvency II), focused on investment and credit
                risk in insurers' balance sheets
Why:            compare capital treatment of the same assets for banks and insurers;
                answer client questions on the Solvency II review
Jurisdiction:   EU, with DNB as the Dutch supervisor
Horizon:        law in force, plus the adopted 2025 review and its delegated acts
Known sources:  Solvency II Directive and Delegated Regulation (EUR-Lex), EIOPA
                guidelines and opinions, DNB Q&As
Overlap:        securitisation, ECAI ratings, ESG risks, real estate
Out of scope:   life and non-life underwriting risk, IORP pensions
Output:         proposal first; then setup and a first compile
```

## Before the new wiki is used

- [ ] The scope, source authority table and topic wikis were confirmed by the user.
- [ ] `data/03-wiki-<topic-slug>/index.md` and `log.md` exist, and the setup is logged.
- [ ] `docs/llm-wiki.md`, `docs/folder-structure.md` and `AGENTS.md` describe the new wiki.
- [ ] Every source to acquire has a route (existing downloader, new downloader, manual) or is marked as a gap.
- [ ] Every article cites the exact versioned file in `data/01-raw` and states legal force.
- [ ] Cross-wiki links point to existing articles.
- [ ] No To verify items remain in articles, or they are listed in the report.
