# High-value datasets (HVD)

## The rule

The Open Data Directive lets the Commission list datasets of particular value. Implementing Regulation (EU)
2023/138 (ELI `http://data.europa.eu/eli/reg_impl/2023/138/oj`) names them and sets how Member States publish
them: free of charge, machine readable, through APIs and as bulk download.

Six categories, from the vocabulary `http://data.europa.eu/bna/asd487ae75`:

| Category | Concept |
|---|---|
| Geospatial | `http://data.europa.eu/bna/c_ac64a52d` |
| Earth observation and environment | `http://data.europa.eu/bna/c_dd313021` |
| Meteorological | `http://data.europa.eu/bna/c_164e0bf5` |
| Statistics | `http://data.europa.eu/bna/c_e1da4e07` |
| Companies and company ownership | `http://data.europa.eu/bna/c_a9135398` |
| Mobility | `http://data.europa.eu/bna/c_b79e35eb` |

Each has narrower concepts in the same vocabulary (for example production and industrial facilities). Look
them up in EU Vocabularies; do not guess a concept id.

## Tagging a dataset

Metadata standard: DCAT-AP HVD 3.0.1, built on DCAT-AP 3.0.1. Two properties make a dataset an HVD:

```turtle
@prefix dcatap: <http://data.europa.eu/r5r/> .

<https://example.org/dataset/1>
    dcatap:applicableLegislation <http://data.europa.eu/eli/reg_impl/2023/138/oj> ;
    dcatap:hvdCategory <http://data.europa.eu/bna/c_dd313021> .
```

Tagged is not the same as valid. The automatic reports include only datasets that pass DCAT-AP HVD in full.
Using the mandatory properties alone does not guarantee that: there are conditions such as "a distribution or
a data service", and the distributions and data services of an HVD carry `dcatap:applicableLegislation` too
(a service also its own `dcatap:hvdCategory`, which may differ from the dataset's). A tagged but invalid
dataset stays visible on the portal and is left out of the report.

In a geocatalogue (ISO 19139) the tag is a pair of keywords written as `gmx:Anchor` elements: one whose link
is the regulation's ELI with the text "High-value dataset", and one whose link is the category concept, inside
a thesaurus block that names the category vocabulary. The geoharvester turns them into the two properties
above. An XSLT for INSPIRE to GeoDCAT-AP exists at `github.com/SEMICeu/iso-19139-to-dcat-ap`.

## Reporting

Article 5(3) of the regulation: each Member State reports to the Commission on its implementation. The first
report was due on 9 February 2025, then every two years; the next is due in February 2027. It contains:

- the list of published HVDs with a reference to their metadata,
- a persistent link to the licence conditions,
- a persistent link to the APIs.

Where relevant also guidance documents and data protection impact assessments.

The intended route has three stages: tag at national level, let the portal harvest the national catalogues and
geocatalogues, then generate the report with the HVD reporting tool at
`https://data.europa.eu/apps/hvd-reporting-tool/`. The tool shows, per country, the datasets, their
categories, APIs and bulk downloads, and the DCAT-AP HVD problems that keep a dataset out of the report.
Results go by email to CNECT-G1@ec.europa.eu with OP-DATA-EUROPA-EU@publications.europa.eu in copy, or through
a survey the Commission announces.

A Member State's part: name the catalogues that hold HVDs so they are harvested, name its HVD contact (by
default its member of the public sector information expert group), keep identifiers persistent and avoid
duplicates across catalogues.

## Reading HVDs

Counts and breakdowns, fast (search facets):

```
edp.py count --hvd                       # all HVD-tagged datasets
edp.py count --hvd --country be          # one country
edp.py facets --hvd --name hvdCategory   # by category
edp.py facets --hvd --name country       # by country
edp.py search --hvd --country be --facet hvdCategory=c_dd313021 --limit 20
```

Detail, with SPARQL, scoped to a country (ran on 8 December 2026):

```sparql
PREFIX dcat:   <http://www.w3.org/ns/dcat#>
PREFIX dct:    <http://purl.org/dc/terms/>
PREFIX dcatap: <http://data.europa.eu/r5r/>
SELECT ?dataset ?category ?title WHERE {
  ?catalogue dct:spatial <http://publications.europa.eu/resource/authority/country/BEL> ; dcat:dataset ?dataset .
  ?dataset dcatap:applicableLegislation <http://data.europa.eu/eli/reg_impl/2023/138/oj> ;
           dcatap:hvdCategory ?category ; dct:title ?title .
} LIMIT 100
```

The reporting tool runs four families of queries: the list of HVDs per country; the details of each (country,
top-level and granular category, original identifier, English title and description, bulk download yes or no,
API yes or no and how it is described); the APIs (distribution identifiers, endpoint URL, endpoint
description, licence); and the bulk downloads (download URL, format, licence). Their full text is on the
manual's page `hvd/sparql_queries`. The same three-phase idea applies when writing your own: find the tagged
datasets, attach distributions and services that are themselves tagged, then read licences and endpoints.

A portal-wide GROUP BY over all HVDs with labels timed out (504). Scope by country or use the facets.
