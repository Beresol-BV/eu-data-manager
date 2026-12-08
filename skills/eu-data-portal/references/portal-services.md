# The portal and its services: what it is, reuse terms, citation, community, competitions, learning

## What the portal is

- A single access point to European open data from international, EU, national, regional, local and geodata
  portals. Funded by the EU, run by the Publications Office with the Commission's department for
  communications networks, content and technology, which owns EU open data policy.
- Three aims: give access to open data and foster its reuse; push for more and better metadata and data from
  EU bodies and European countries; teach people what open data makes possible.
- A metadata catalogue in DCAT-AP, stored as RDF, with descriptions machine translated into the 24 official
  EU languages. Machine translation can be worse than a human one: prefer the original language when a
  description matters.
- Three audiences: data providers (official representatives of supranational, national and local public
  administrations, who publish on their own authority), data users, and data literacy.
- Besides datasets it offers the academy, studies (Open Data Maturity, the economic impact of open data),
  news and data stories, the metadata quality dashboard, a licensing assistant
  (`https://data.europa.eu/en/training/licensing-assistant`), file storage on request, events, a newsletter,
  and its whole source code at `gitlab.com/dataeuropa`.
- Ways to contribute: feedback through the form, suggesting a portal to harvest, sharing a reuse story.

History in one line each: 2003 first directive on reuse of public sector information; 2011 Commission
decision on reuse of its documents; 2012 EU Open Data Portal (EU institutions); 2013 amending directive; 2015
European Data Portal (countries); 2019 Open Data Directive (EU) 2019/1024; 2020 European strategy for data;
2021 the two portals merge into data.europa.eu; 2022 Data Governance Act, applied from 2023 with the register
of protected public-sector data on the portal; 2024 the high-value datasets regulation applies; 2025 first
high-value dataset reporting. The portal is the Publications Office's contribution to the European open data
space, the public-data part of the single market for data.

## Reuse terms

- **Metadata** of the portal: the EU has waived its rights under CC0 1.0. Copy it freely.
- **Editorial content** of the portal owned by the EU: CC BY 4.0 unless stated otherwise (Commission Decision
  2011/833/EU on the reuse of Commission documents). Credit the source and mark changes.
- **Each dataset** has its own licence, stated on its distributions. Most are open licences (CC BY 4.0 is the
  most common). A dataset without licence information follows the terms of the portal it was harvested from:
  go and read them.
- Logos, trade marks and third-party material are excluded. Copyright questions:
  op-copyright@publications.europa.eu.
- Harvested metadata can contain personal data such as contact names and emails. The portal republishes it as
  the source published it; corrections go to the source first.
- The portal's legal notice reminds that only the Official Journal is authentic for EU law.

Before reusing a dataset in a product: read the licence on the distribution you download, keep the attribution
text and link, and record the date you read it.

## Citing a dataset

The dataset page has a "Cite" button with four styles: EU Data Citation, APA, Harvard, Vancouver. The EU style
follows the Publications Office's guide (Data citation: a guide to best practice, 2022, doi 10.2830/59387).
Its elements, in order:

1. author(s): up to three, then "et al."; a corporate author counts;
2. title, in quotes, with a short code in parentheses if the dataset has one;
3. version, the one actually used;
4. publisher, unless already the author (a repository is not automatically the publisher);
5. date of publication, with "updated" where the data changes; ISO dates or the Interinstitutional Style
   Guide's format;
6. date accessed, when the data can change;
7. persistent identifier as a link (DOI, or the `http://data.europa.eu/88u/dataset/...` URI). Test the link.

Shape: `Publisher or authors, 'Title' (code), version, year (updated date), accessed date, persistent link`.

## Previews

CSV distributions: table and chart preview. WMS, OGC API Features, GeoJSON and some real-time sources: map
preview (see `geospatial.md`). A failing preview is usually the source file or its URL.

## Collaboration channel

`https://data.europa.eu/dashboard/en/community/collaboration-channel`, after signing in with EU Login. Two
groups: "Data providers" (restricted to official representatives of public administrations who publish on the
portal; request to join) and "Data reusers" (open to all). Members follow topics and conversations, get
notifications by email or on the site, comment, and propose topics and conversations to the community
managers. Providers can open conversations in their group without validation.

## Competition platform

Data challenges run on the portal. Hosts must be official data providers of the portal; they register by
email request, fill a competition form (overview, data, code, leaderboard, additional information) and wait
for the portal team's review. Participants submit a "notebook" (title, public abstract, solution file) which
must be set public; scores from 0 to 1 and the leaderboard appear after the end.

Rules worth knowing before proposing or entering one (terms of 1 May 2026): participants are 18 or over; every
submission uses at least one dataset from the portal; no prizes or money, winners get a certificate; hosts
cannot promote paid products or use submissions commercially without permission; participants keep ownership;
appeals within 10 days, answered within 14; submissions may be kept for up to two years.

## Learning and publications

- **data.europa academy** (`https://data.europa.eu/en/academy`): free lessons, courses and learning paths
  with a quiz and certificate, filterable by profile, theme, level and format. Questions:
  academy@data.europa.eu.
- **Open Data Maturity** assessment: yearly since 2015, four dimensions (policy, portal, impact, quality),
  country profiles and a report.
- Data stories, news, studies, an events calendar, a monthly newsletter, EU Open Data Days, and the archive
  of the EU Datathon (2017 to 2022).
- Guides: data quality guidelines, data citation guide, data visualisation guide, data in publications guide.

## Accessibility

The website targets EN 301 549 v3.2.1 and WCAG 2.1 AA and is partially compliant. Relevant when embedding
portal pages or advising a client to rely on them.

## Contacts

| For | Where |
|---|---|
| Harvesting requests, general questions, events to list | contact form, `https://data.europa.eu/en/contact-us` |
| Catalogue access, DPI, competitions | OP-DATA-EUROPA-EU@publications.europa.eu |
| High-value dataset reporting | CNECT-G1@ec.europa.eu |
| Copyright | op-copyright@publications.europa.eu |
| Academy | academy@data.europa.eu |

## Words the manual uses

DCAT-AP: the EU profile of the W3C catalogue vocabulary. GeoDCAT-AP, StatDCAT-AP: its geospatial and
statistical extensions. ADMS: vocabulary for identifiers and asset descriptions. Controlled vocabulary or
authority table: a fixed list of concepts with URIs. Harvesting: scheduled copying of metadata from a source
catalogue. Distribution (older word: resource): one file or link of a dataset. Triplestore: the database
behind SPARQL. SHACL: the language of the validation shapes. MQA: the metadata quality assessment. NSIP,
ERPD: the national single information points and the EU register for protected public-sector data. PSI:
public sector information. ELI: the identifier scheme for legislation. SDMX: the statistical exchange
standard.
