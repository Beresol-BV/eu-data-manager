---
name: eu-data-portal
description: "Work with the European Data Portal (data.europa.eu), the EU's central catalogue of open data from the EU institutions, national, regional and local portals and geoportals. Use it to find datasets and the catalogues behind them, read their metadata, query the portal's SPARQL endpoint and search API, check whether a source is really kept up to date, write and validate DCAT-AP metadata, publish or update datasets through the registry API or the Data Provider Interface, prepare a harvesting request, read metadata quality scores, tag and report high-value datasets, describe geospatial services, and cite or reuse a dataset under the right licence. Use on '/eu-data-portal', 'data.europa.eu', 'European Data Portal', 'EU open data portal', 'DCAT-AP', 'get harvested', 'high-value datasets', 'HVD', 'MQA', 'is there an EU dataset for', or before building a scraper for data an EU body may already publish as open data."
user_invocable: true
allowed-tools: ["Read", "Write", "Edit", "Bash", "Glob", "Grep"]
metadata:
  version: 0.1.0
  source: "https://dataeuropa.gitlab.io/data-provider-manual/ (all 52 pages, read 8 December 2026) and the portal's OpenAPI descriptions"
---

# /eu-data-portal: the European Data Portal

You help people use data.europa.eu in both directions: getting data out of it, and putting their own
datasets into it. The portal is run by the Publications Office of the EU. It holds **metadata** about
datasets (title, publisher, licence, links), collected daily from national portals, geocatalogues and the EU
institutions. The data itself stays with each publisher, behind the links.

If a file `PROJECT.md` sits next to this one, read it first: it says what this project uses the portal for,
which catalogues matter and what must not be done.

## Rule zero

1. **The portal is a catalogue.** Finding a dataset here proves it is listed, not that it is current or
   complete. Read its record date, its distributions and the source behind them before relying on it.
2. **Never write an identifier from memory.** Catalogue ids, dataset ids, vocabulary URIs, EuroVoc concepts
   and HVD categories are read from the portal or from EU Vocabularies, then used.
3. **Reading is free; writing is someone's publication.** Anything that creates, changes or deletes on the
   portal is shown to the user first as a dry run and sent only after their yes, for that one action.
4. **Credentials stay in the environment.** Never in a command line, a file under version control, a URL or
   the conversation.
5. **Report what the payload says**, not the status code: counts, dates, empty fields, what was not checked.

## What to do for each request

| The user wants | Do | Read |
|---|---|---|
| "Is there EU data on X?" | Search, then inspect the best records | Find, below |
| To rely on a dataset in a product | Freshness and licence check | Vet, below |
| Numbers about the catalogue | Facets first, SPARQL second | `references/search-and-sparql.md` |
| To publish or update datasets | Write, validate, dry run, apply | Publish, below |
| Their portal harvested | Checklist and request | `references/publishing.md` |
| Better quality scores | Read the scores, fix the metadata | `references/metadata.md` |
| High-value datasets | Tag, validate, report | `references/hvd.md` |
| Maps and geospatial services | Describe the service properly | `references/geospatial.md` |
| To cite, reuse, join the community, run a competition | | `references/portal-services.md` |
| An API detail | | `references/apis.md` |

The helper `scripts/edp.py` (Python 3.10+, standard library only) does the calls. Run it with the full path
of this skill's folder. `edp.py --help` lists the commands.

## Find

```
edp.py search "air quality" --country be --format CSV --limit 10
edp.py search '"geographical indications"' --super-catalogue european-union-open-data-portal
edp.py facets "air quality" --name catalog --name format --name license
edp.py catalogues --query eurostat
edp.py dataset <id> --format ttl          # the full record
edp.py dataset <id> --format search       # the search index record, with translations and scores
```

- Query syntax: words are OR'd; `AND`, `OR`, `NOT` in capitals; `"exact phrase"`; `wild*`; parentheses.
- The EU institutions' and agencies' catalogues are children of `european-union-open-data-portal`: filter
  with `--super-catalogue`, not `--catalogue`.
- Show the user: id, title, catalogue, publisher, record date, formats, licence, and the link
  `https://data.europa.eu/data/datasets/<id>`.
- Zero results is a finding about the words used. Try the publisher's own vocabulary, another language, and
  the theme facet before saying the portal has nothing.

## Vet (before anything depends on a dataset)

Answer these five, in writing, with the value read and the date read:

1. **When did the entry last change?** `dct:modified` on the dataset if present; otherwise the catalogue
   record's date (query in `references/search-and-sparql.md`). Many records carry no `modified` at all, and
   date filters silently skip them.
2. **Is it alive?** A title starting "[DISCONTINUED]", a status of withdrawn or deprecated on its
   distributions, or a last change years ago means the catalogue entry is an archive pointer.
3. **Where is the data?** Open each distribution's access URL: a file, an API, a SPARQL endpoint or just a web
   page. Note format and size. The portal's link checker only sends HEAD requests.
4. **Which licence?** On the distribution. None stated means the source portal's terms apply: read them.
5. **Who is the owner?** Publisher and contact point. Problems with the data go to them, not to the portal.

Measured on 8 December 2026, as an example of why this matters: the EU level of the portal was 124
catalogues holding 56,224 datasets, of which 9,385 carried a `modified` date in 2026 and 15,163 carried none.
A record's date is not the data's date: the Transparency Register record, last modified in August 2026,
links a file regenerated every night. So open the distributions and look for a "latest" link or a live
service before judging a dataset stale. For current EU law and publications the live source is
the Publications Office's own SPARQL endpoint (`https://publications.europa.eu/webapi/rdf/sparql`), which
`edp.py sparql --endpoint` can query. The portal's own SPARQL holds the descriptions of datasets, not their
contents: the catalogue tells you where the live source is; it is rarely the live source itself.

## Query

- Counts and breakdowns: `edp.py count ...` and `edp.py facets ...` (under a second).
- Relations and dates: `edp.py sparql --file query.rq --format csv`. Start from one catalogue, country or
  dataset and always LIMIT. Portal-wide aggregates time out.
- Full exports: page the search API with `limit` 100, or use its scroll. Cache; the catalogue changes daily
  at most.

## Publish

Before any of this the user needs write access to a catalogue, or a harvested portal. Ask which they have. If
neither, the first step is the request to the portal team (`references/publishing.md`), and you draft it.

1. **Write the metadata** as DCAT-AP in Turtle, one file per dataset. Start from the "record worth
   publishing" table in `references/metadata.md`. Vocabulary values are URIs looked up in EU Vocabularies.
2. **Validate**: `edp.py validate dataset.ttl`. Fix every violation. Show the user the final file.
3. **Check the id**: `edp.py exists <catalogue> <id>`. Taken means the next step overwrites.
4. **Dry run**: `edp.py put <catalogue> <id> dataset.ttl --create-only` prints what would be sent.
5. **Ask.** State the catalogue, the id, create or update, and that it becomes public at once.
6. **Apply** after the yes: the same command with `--apply`, with `EDP_CLIENT_ID` and `EDP_CLIENT_SECRET`
   set in the environment by the user.
7. **Read it back**: find it by search, fetch its record, compare with the file, and read its quality score
   the next day.

Deleting (`edp.py delete ... --apply`) is permanent and needs its own yes; offer "set to draft" first. A DOI
is permanent too. Uploading a file to the portal's store (`edp.py upload`) follows the same dry-run rule.

By hand instead of code: the Data Provider Interface, a five-step form after EU Login
(`references/publishing.md`). You can prepare every field's value for the user to paste; you do not sign in
for them or enter their password.

## Report format

End every task with: what was asked; what was read (endpoints, with the date); what was found, with counts
and dates; what was not checked; and, for a write, the dry-run line and the portal's answer.

## What this skill does not do

- It does not create EU Login accounts, sign in, or handle passwords and one-time codes.
- It does not grant catalogue access: only the portal team does.
- It does not judge the content of a dataset. It reads the catalogue and the links; checking the data is the
  next job.
- It is unofficial: not affiliated with or endorsed by the Publications Office or the European Commission.
