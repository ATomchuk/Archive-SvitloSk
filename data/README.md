# Archive-SvitloSk - data branch

This branch contains **generated archive data only**. Do not edit it manually;
the nightly pipeline is the only writer.

- `data/index.json` - list of published months with SHA-256 (PWA entry point).
- `data/months/YYYY-MM.json` - monthly archive (`archive-month` 1.0 contract).
- `data/status/nightly.json` - operational status of the latest build.

Public base URL: https://atomchuk.github.io/Archive-SvitloSk/data/

Code, schemas and documentation live on `main`. Code is MIT; derived data is
CC BY 4.0. Primary source: JSC "Khmelnytskoblenergo" (hoe.com.ua); upstream
processing: Parser-SvitloSk-2.

Bootstrap placeholder until the first data publication: `data/index.json` will
appear after the first successful pipeline run.
