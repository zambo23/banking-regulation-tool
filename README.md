# banking-regulation-tool

A "second brain" for **EU banking regulation and the Basel Framework, focused on credit risk**.

Banking is a highly regulated industry. The body of rules is huge, changes often, and is not always easy to interpret correctly. Consulting firms have built a business on it, charging banks and other financial institutions for interpretations and implementation plans. This tool does much of that work from the official texts: quickly, at low cost, and with every point traceable to its source.

With this tool you can:

- get advice on a specific question (e.g. "How do I derive the observed downturn LGD?"), with every point cited to the text it rests on;
- write a LinkedIn post for your clients on the latest regulatory news;
- draft a validation plan for a credit risk model, with all the relevant references to take into account;
- plan the bank's regulatory goals and activities from the regulators' published priorities and work programmes.

## How it works

Python scripts download the official texts from EUR-Lex, the EBA, ECB Banking Supervision, ESMA and the Basel Committee (BIS), and track every version in Excel registers. An AI coding agent (Claude Code, Codex, …) then compiles those texts into an interlinked Markdown wiki. Every claim is cited to the article or paragraph, its legal force is stated, and it points to the exact file version it relies on. When a source changes, the wiki shows which articles have gone stale.

It follows the *LLM Wiki* pattern popularised by Andrej Karpathy: compile the documents once into a maintained knowledge base, instead of re-reading raw PDFs for every question.

```text
 EUR-Lex·EBA·ECB·ESMA·BIS     data/00-source            data/03-wiki-*             data/04-output
 ─────────────────── ──►  registers (.xlsx)    ──►  interlinked Markdown   ──►  memos, comparisons,
   src/ downloaders       data/01-raw (texts)       wiki, written by the        reports
                          versioned, immutable      agent per AGENTS.md
                          data/02-raw-md (PDF→md)
```

## What it covers

| Source | Script | What is downloaded |
| --- | --- | --- |
| EUR-Lex, via the EBA Interactive Single Rulebook act list | `cli.py isrb` (`download_isrb.py`) | CRR, CRD, BRRD, DORA, … the current consolidated text (or the original act if never amended) |
| EBA publications | `cli.py eba <type>` (`download_eba_publications.py`) | `guidelines`, `rts`, `its`, `reports`, `cp` (consultation papers), `other` (work programmes, roadmaps, discussion papers, peer reviews, …) |
| EBA Single Rulebook pages | `cli.py eba-sr` (`download_eba_single_rulebook.py`) | the final texts of every regulatory product (guidelines, RTS, ITS, …) with their status, application date and compliance deadline, including older guidelines missing from the publications listing |
| ECB Banking Supervision | `cli.py ecb` (`download_ecb_guides.py`), `cli.py ecb-prio` (`download_ecb_priorities.py`) | supervisory guides and supervisory priorities, with superseded editions tracked |
| ESMA library | `cli.py esma` (`download_esma.py`) | the "Guidelines and Technical standards" section: guidelines, final reports, compliance tables |
| Basel Framework (BIS) | `cli.py basel` (`download_basel.py`) | the BCBS standards, chapter by chapter: current and forthcoming versions, with past versions listed in the register |

The corpus is about 2,500 documents. The wiki deliberately covers **credit risk** first:

- **core:** the definition of default, the standardised approach, IRB, credit risk mitigation, NPE, provisioning, loan origination, large exposures, counterparty credit risk and securitisation;
- **context:** own funds, Pillar 2, governance and stress testing, as far as they bear on credit risk.

Other areas are compiled only on request.

## Quick start

Requirements: Python 3.10+, [uv](https://docs.astral.sh/uv/) and, optionally, [poppler](https://poppler.freedesktop.org/) (`pdftotext`), which the scripts use to read EBA references from PDFs and the agent uses to read PDFs.

```bash
git clone git@github.com:zambo23/banking-regulation-tool.git
cd banking-regulation-tool
uv sync                         # create .venv and install the locked dependencies
brew install poppler            # macOS; apt install poppler-utils on Debian/Ubuntu

uv run src/cli.py update                 # every downloader, in parallel
uv run src/cli.py isrb                   # or one source: EU acts (EUR-Lex)
uv run src/cli.py eba guidelines rts     # EBA publications: guidelines, rts, its, reports, cp
uv run src/cli.py ecb                    # ECB supervisory guides
uv run src/cli.py ecb-prio               # ECB supervisory priorities
uv run src/cli.py esma                   # ESMA guidelines and technical standards
uv run src/cli.py basel                  # Basel Framework chapters (BCBS standards)
uv run src/cli.py eba-sr                 # EBA Single Rulebook product pages
uv run src/cli.py md                     # convert new PDFs to Markdown (update does it too)
uv run src/cli.py graph                  # interactive map of the documents and the wiki
```

Every command accepts `--check`, which reports what is new or outdated without downloading anything. See [`docs/tooling.md`](docs/tooling.md) for all options. The scripts are safe to re-run daily. A changed document is saved as a new version next to the old one, and both are logged in the register's `history` sheet.

`data/` is git-ignored: the downloaded texts and the wiki stay on your machine.

## Working with the agent

Start your agent from the repository root. It reads [`AGENTS.md`](AGENTS.md) (Claude Code reads it through `CLAUDE.md`), which points to the rules in `docs/`: [the wiki's scope, legal force and citation rules](docs/llm-wiki.md), [the workflows](docs/workflows.md) and [the downloader notes](docs/downloaders.md). Then just ask:

| Goal | Example prompt |
| --- | --- |
| Plan a topic | `Propose the sources for "collateral valuation"; flag gaps; don't compile yet.` |
| Compile | `compile "definition of default"` |
| Ask | `When can a forborne exposure return to non-defaulted status? Cite the sources.` |
| Client memo | `Senior consultant; client: bank. LGD downturn. Write a memo.` |
| Health check | `audit`: stale sources, uncompiled changes, broken links, duplicates, gaps |

What the agent does by default:

- states the legal force of every claim: law, comply-or-explain guidelines, ECB expectations, non-binding reports or proposals;
- separates what it checked against a downloaded text from what it is recalling from its own knowledge, which it marks *To verify*;
- asks before merging, deleting or reorganising anything in the wiki.

Ready-made session prompts are in `docs/`: [a regulatory strategy consultant](docs/agent-prompt-strategy-regulation.md) for client questions and memos, [a credit risk model validator](docs/agent-prompt-model-validator.md) for validation plans and reports, [a bank executive planning around regulators' priorities](docs/agent-prompt-regulators-priorities.md) for a yearly regulatory plan, and [a weekly LinkedIn post](docs/agent-prompt-linkedin-post.md) on the latest regulatory news.

## Repository layout

```text
src/                    download scripts, cli.py (entry point), register.py (shared Excel code), convert_pdfs.py (PDF to Markdown), source_map.py (map page)
data/00-source/         one Excel register per source: `documents` (current) + `history` (all versions)
data/01-raw/            downloaded texts, never edited; old versions kept next to new ones
data/02-raw-md/         Markdown versions of the PDFs in data/01-raw
data/03-wiki-banking-regulation/ the knowledge base (one data/03-wiki-<topic>/ folder per general topic): index.md, log.md, <topic>/<article>.md
data/04-output/         disposable outputs: memos, reports, graphs
docs/                   wiki rules, workflows, folder structure, tooling, downloader notes, agent prompts
AGENTS.md               the entry point every agent reads (CLAUDE.md points to it); links the rules in docs/
```

## Design choices

- **Sources are immutable.** Files in `data/01-raw` are never edited or renamed; the registers track them by path.
- **Citations are versioned.** Each wiki article lists the exact file it relies on, such as a CRR consolidation date or an EBA `_vN` version, so an audit can tell when it's out of date.
- **Legal force is explicit.** EBA RTS/ITS files are the EBA's *final drafts*: the adopted law is the Commission regulation in EUR-Lex. Consultation papers are never presented as rules in force.
- **No scraping of EUR-Lex pages.** EUR-Lex returns a bot challenge to scripts, so acts are resolved through the Publications Office SPARQL endpoint and downloaded from Cellar.

## Limitations

- **Not downloaded yet:**
  - Commission delegated and implementing regulations (the adopted RTS/ITS);
  - ECB Regulations;
  - the EBA Q&A;
  - national law and national supervisory guidance.
  
  The agent flags claims that rely on these.
- **EBA versions are inferred** from HTTP headers and file contents, because the EBA publishes no version metadata. The `later_same_reference` column is only a hint that a document may be superseded.
- **No tests yet,** and no build or lint setup.
- **Not legal advice.** The output supports analysis, but the primary texts remain authoritative.

Copyright (c) 2026 Marco Zamboni. All rights reserved. Licensed under the MIT License.