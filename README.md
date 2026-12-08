# eu-data-manager: a Claude skill for the European Data Portal

`/eu-data-portal` teaches Claude to work with [data.europa.eu](https://data.europa.eu), the EU's central
catalogue of open data: find datasets and check whether they are really kept up to date, query the portal's
search API and SPARQL endpoint, write and validate DCAT-AP metadata, publish datasets, prepare a harvesting
request, and handle high-value datasets.

It is built from the portal's own documentation (all 52 pages of the
[data provider manual](https://dataeuropa.gitlab.io/data-provider-manual/), read on 8 December 2026), its
OpenAPI descriptions, and calls made against the live portal.

> Unofficial. Not affiliated with or endorsed by the Publications Office of the EU or the European
> Commission. The portal changes; every reference file says what was measured and when.

## What it does

| You ask | What happens | Changes anything on the portal? |
|---|---|---|
| "Is there EU data on X?" | Searches, filters by country, catalogue, theme, format; shows id, publisher, dates, licence | No |
| "Can we rely on this dataset?" | Five checks: last change, alive or discontinued, where the data really is, licence, owner | No |
| "How many, by what?" | Counts and breakdowns from search facets; SPARQL for relations and dates | No |
| "Validate my metadata" | Sends the file to the portal's DCAT-AP validator and lists every violation | No |
| "Publish this dataset" | Writes the DCAT-AP, validates, checks the id, shows a dry run, sends after your yes | Yes, after your approval |
| "Get our portal harvested" | Fills the portal's checklist and drafts the request | No |
| "Tag and report our high-value datasets" | The two properties, validity conditions, counts and queries for the report | Only through your own catalogue |
| "Why is our quality score low?" | Reads the scores per dimension and says what to fix | No |

## Install

**Claude Code, as a plugin**

```
/plugin marketplace add Beresol-BV/eu-data-manager
/plugin install eu-data-portal@beresol
```

**Or copy the skill into a project**

```
git clone https://github.com/Beresol-BV/eu-data-manager
cp -r eu-data-manager/skills/eu-data-portal your-project/.claude/skills/
```

Then type `/eu-data-portal` followed by what you need.

Optional: put a `PROJECT.md` next to `SKILL.md` saying what your project uses the portal for, which
catalogues matter and what must never be done. The skill reads it first.

## The command-line helper

`skills/eu-data-portal/scripts/edp.py` needs Python 3.10 or later and nothing else. It works without Claude.

```
edp.py search "air quality" --country be --format CSV --limit 10
edp.py count --hvd --country be
edp.py facets --hvd --name hvdCategory
edp.py catalogues --query eurostat
edp.py dataset <id> --format ttl
edp.py sparql --file query.rq --format csv
edp.py sparql --file query.rq --endpoint https://publications.europa.eu/webapi/rdf/sparql
edp.py validate dataset.ttl
edp.py quality catalogue <catalogue-id>
edp.py exists <catalogue-id> <dataset-id>
edp.py put <catalogue-id> <dataset-id> dataset.ttl --create-only          # dry run
edp.py put <catalogue-id> <dataset-id> dataset.ttl --create-only --apply  # sends it
```

Reading needs no account. Writing needs a service account for a catalogue you manage, which the portal team
grants. Give it through the environment, never on the command line:

```
export EDP_CLIENT_ID=...
export EDP_CLIENT_SECRET=...
```

Every command that changes the portal prints what it would do and stops, unless `--apply` is given.

## What is in the skill

| File | Covers these sections of the portal's documentation |
|---|---|
| `SKILL.md` | The procedure: find, vet, query, publish, report |
| `references/apis.md` | API documentation, access control and tokens, the store |
| `references/publishing.md` | How to publish: harvesting, request checklist, protected-data register, registry API, Data Provider Interface, DOIs; F.A.Q. |
| `references/metadata.md` | Metadata model, metadata quality, data quality |
| `references/search-and-sparql.md` | Search, regular expressions, SPARQL |
| `references/hvd.md` | High-value datasets: annotation, geospatial annotation, reporting, queries, F.A.Q. |
| `references/geospatial.md` | Geospatial topics, geocatalogue harvesting, OGC API Features in metadata, map preview |
| `references/portal-services.md` | The portal, publications and events, academy, collaboration channel, competition platform, data citation, data visualisation, accessibility, legal notice, glossary |

## Three things we measured that the documentation does not say

1. **The catalogue is not the data, and a record's date is not the data's date.** On 8 December 2026 the
   EU level of the portal was 124 catalogues holding 56,224 datasets. 9,385 carried a `modified` date in 2026
   and 15,163 carried none. Yet the Transparency Register record, last modified in August, links a file that
   is regenerated every night. Open a dataset's links before you judge whether it is current, and look for a
   "latest" link among its distributions.
2. **Date filters skip records without a date.** Many records carry no `modified` value. Use the catalogue
   record's date instead; the query is in the search reference.
3. **Portal-wide SPARQL aggregates time out.** Scope queries to a catalogue or a country, and use search
   facets for counts.

## Tests

```
python -m unittest discover -s tests -v
```

The tests never call the network. They prove, among other things, that no write is sent without `--apply`
and that a token never reaches the output.

## Licence

MIT, see `LICENSE`. The portal's metadata is CC0; its editorial content is CC BY 4.0 (European Union). The
reference files are our own summaries of that documentation.

Made by [Beresol](https://beresol.eu), Brussels. Questions: hello@beresol.eu
