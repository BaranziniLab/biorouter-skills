# FAIR research-object inventory

List every object the package holds or points to, so a reader knows what can be found, reached, read by a program and reused, and under what terms. One row per object in `INVENTORY.csv`:

| Column | Content |
|---|---|
| `object` | name or path |
| `kind` | data, code, model, figure, protocol, report, environment |
| `identifier` | a persistent identifier (DOI, accession, repository tag, commit hash) or `none` |
| `where` | where it is stored, and whether it is in the package, public elsewhere or restricted |
| `access` | open, on request, restricted by agreement (name the agreement) |
| `format` | an open format a program can read, or the closed format and its reader |
| `licence` | the licence for this object, which may differ from its neighbours (code Apache-2.0, data CC BY 4.0, a restricted dataset "per data use agreement") |
| `metadata` | the file that describes it (README, data dictionary, codebook) |
| `provenance` | where it came from and which script made it |

Checks:

- Every raw and final data file, every script folder and the environment file has a row.
- Each row has its own licence or an explicit "no licence stated, all rights reserved"; one package-wide licence line does not cover third-party data.
- Findable: an identifier or a stable address. Accessible: the access route is stated even when the data are restricted. Interoperable: a format a program can read. Reusable: licence plus provenance.
- Restricted data have an access route and a description, never the data. Patient-level data stay in the approved place.

A package can pass with restricted objects as long as each says how to ask for access and what a replicator without access can still do (synthetic or sample data, a documented restricted-data workflow).
