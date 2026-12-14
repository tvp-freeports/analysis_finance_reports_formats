# analysis_finance_reports_formats

![grants](validation/report/badges/grants-total.svg)
![coverage](validation/report/badges/grants-coverage.svg)
![check-grants](validation/report/badges/check-grants.svg)

![ci](ci/report/badges/ci-status.svg)
![tests.formats.integration](ci/report/badges/tests-formats-integration.svg)
![tests.formats.single_page](ci/report/badges/tests-formats-single_page.svg)
![docs.python](ci/report/badges/docs-python.svg)
![lint.python](ci/report/badges/lint-python.svg)

A **freeports formats repository**: the format definitions under `content/`, the reference outputs
their test suites are checked against under `tests/formats/`, and the signed statements about both
under `validation/`.

```sh
make init                             # first time: point git at .githooks/
make test                             # the per-page suite — the development loop
make ci-fast                          # what the commit hook runs: lint, tests, report, verdict
make help                             # every target, with a line each
```

**Two command surfaces, one vocabulary.** `make` changes *this* repository — it writes the
measurements, refreshes the committed reports, and rewrites the manifest when it is entitled to.
`freeports-dev` and `freeports-validate` answer questions *about* a repository, including one that
is not yours, and write only where you point them:

```sh
freeports-dev make-tests <FORMAT>              # write a format's reference output
freeports-dev page lines -f <FORMAT> -p <N>   # look at a page while writing a format
freeports-dev test --repo <path> --all         # somebody else's repository, both suites
freeports-dev ci-report --repo <path> -f json  # their figures, as a model to query
freeports-validate check-grants                # verify every claim made in validation/
```

Every target is one of those commands with `--repo` pointed here, so the two never disagree:
`make test-fast` is `freeports-dev test --fast`, `make ci-check` is `freeports-dev ci-check`, and
`make check-grants` is `freeports-validate check-grants`. On Windows the targets are typed
`make.bat <target>` from `cmd` or PowerShell — a shim that starts a POSIX shell and calls the same
`Makefile`.

## What each format extracts

<!-- formats-coverage:begin -->
<!-- A snapshot, measured from the reference outputs committed under `tests/formats/`. -->

**✅ reads it · ⬜ does not.** A ✅ means this repository gets that datum out of the reports of that
format; an empty box means nothing of it comes out.

Measured on **2026-10-03**, from the 35 of this repository's 37 test documents that have a
reference output: a ✅ is at least one row in the right table of the right reference output, so it
says the recipe works on the documents we have, not that it reads every occurrence in every
report. An empty box has two causes the table itself cannot tell apart — the reports of that
format do not carry the datum, or this repository does not read it yet — and **What is missing**,
below, says which is which.

**This is a snapshot and it can go stale.** What is true is what the suite says when you run it:
`make test-all`, and `freeports-dev coverage` for which documents are covered at all.

| format | holdings | maturity or coupon | fund assets | management company | investment managers | SFDR article | ESG indicators | renamings and mergers |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| `AMUNDI-EN24` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ⬜ | ✅ |
| `AMUNDI-IT24` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ⬜ | ⬜ |
| `ANIMA-EN23` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ⬜ | ⬜ |
| `ANIMA_SGR-IT24` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ⬜ | ✅ |
| `ANIMA_SICAV-EN24` | ✅ | ✅ | ⬜ | ✅ | ✅ | ⬜ | ⬜ | ⬜ |
| `ARCA-IT24` | ✅ | ✅ | ✅ | ⬜ | ⬜ | ✅ | ⬜ | ⬜ |
| `ASTERIA-EN23` | ✅ | ✅ | ⬜ | ✅ | ✅ | ⬜ | ⬜ | ⬜ |
| `ASTERIA-EN24` | ✅ | ✅ | ⬜ | ✅ | ✅ | ✅ | ⬜ | ⬜ |
| `CARNE-EN23` | ✅ | ✅ | ✅ | ✅ | ⬜ | ✅ | ⬜ | ⬜ |
| `DANSKEINVEST-EN24` | ✅ | ✅ | ⬜ | ✅ | ✅ | ✅ | ⬜ | ✅ |
| `EURIZON-EN21` | ✅ | ✅ | ⬜ | ✅ | ✅ | ⬜ | ⬜ | ⬜ |
| `EURIZON-EN23` | ✅ | ✅ | ✅ | ✅ | ✅ | ⬜ | ⬜ | ⬜ |
| `EURIZON-IT24` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `FIDEURAM-EN23` | ✅ | ✅ | ✅ | ✅ | ✅ | ⬜ | ⬜ | ⬜ |
| `FIDEURAM-IT24` | ✅ | ✅ | ✅ | ✅ | ✅ | ⬜ | ⬜ | ⬜ |
| `FINECO-EN23@IR` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ⬜ |
| `FINECO-EN23@LUX` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ⬜ | ⬜ |
| `KAIROS-EN23` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `MEDIOLANUM-EN23` | ✅ | ⬜ | ⬜ | ✅ | ✅ | ⬜ | ⬜ | ⬜ |
| `MEDIOLANUM-EN24` | ✅ | ✅ | ⬜ | ✅ | ✅ | ⬜ | ⬜ | ⬜ |
| `MEDIOLANUM-ES24.A` | ✅ | ✅ | ✅ | ✅ | ✅ | ⬜ | ⬜ | ⬜ |
| `MEDIOLANUM-ES24.B` | ✅ | ✅ | ⬜ | ✅ | ✅ | ⬜ | ⬜ | ⬜ |
| `MEDIOLANUM-IT24.A` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ⬜ |
| `MEDIOLANUM-IT24.B` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ⬜ | ⬜ |
| `UBS-EN23` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ⬜ |

*maturity or coupon*: the two fields a holding carries when it is a bond — the two that tell a bond
from an equity in the first place.

<!-- formats-coverage:end -->

## What is missing

One row per datum: how many of the 25 formats leave it empty, and what is behind it. The two
causes an empty box cannot distinguish — *the reports do not carry it* and *this repository does
not read it yet* — are separated here wherever it has been checked.

| datum | formats without it | what is behind it |
|---|:-:|---|
| holdings | 0 | every format reads them; they are what a format is written for first |
| maturity or coupon | 1 | `MEDIOLANUM-EN23` only, and it is **not a gap**: its nine holdings are all equities, so there is no bond to date |
| fund assets | 8 | **a gap**. On all eight the statement of net assets is laid out in a way no current recipe reads |
| management company | 1 | **a gap**. `ARCA-IT24` writes the name in prose only, never beside a label that says what it is |
| investment managers | 2 | **a gap**. `ARCA-IT24`, above, and `CARNE-EN23`, whose page 4 names one manager for every fund and a second for the dollar-denominated part of one of them |
| SFDR article | 10 | **the interesting column.** Measured: all ten have a test document carrying a page titled with the periodic disclosure, so the datum is in reach for every one of them. What stops it differs — some have no recipe for that page, while others have one and still write no row, because the disclosure names a fund that is not among the funds of interest (`EURIZON-EN23` has the recipe and the page, and no row) |
| ESG indicators | 20 | mostly **not a gap**: the indicator table is the rarest thing in this collection, and most of these reports do not publish it at all |
| renamings and mergers | 20 | mostly **not a gap**: most reports record no such event in the year. Measured elsewhere in this project: across 125 documents of three Italian formats, zero renamings |

One more thing this table cannot show:

- **`ANIMA_SGR-IT24/5` and `EURIZON-EN23/2` have no reference output at all**, so nothing of theirs
  is measured above, although both documents are in the repository and both are covered by the
  per-page suite.

## What this repository has been vouched for

<!-- freeports-validate:begin -->
<!-- Written by `freeports-validate report`. Anything between the markers is replaced. -->

519 grants by 1 contributor under 1 methodology; coverage 519/896 (58%); check-grants: passing

*Generated by `freeports-validate report`, and demonstrative: it shows what this repository's validation documents claim as of one run, not that the data is correct. To be sure of any line, run `freeports-validate check-grants` yourself.* [What these claims are worth: the general methodology](https://docs.freeports.org/en/stable/validation/general_methodology.html).

| Methodology | Grants | Coverage | Adopted by |
| --- | ---: | ---: | --- |
| [basic check](https://docs.freeports.org/en/latest/_sources/validation/methodologies/basic_check.rst.txt) | 519 | 519/896 (58%) | Oreste Sciacqualegni |

<!-- freeports-validate:end -->

### The same claims, six other ways

Each page below is one of the three lookup subcommands written down for the whole repository at
once, rather than for the one file, contributor or methodology you would name on the command line.

| Page | The same view as |
|---|---|
| [By file — who vouched for it](validation/report/file-contributor.md) | `freeports-validate who-grants <file>` |
| [By file — under which methodology](validation/report/file-methodology.md) | `freeports-validate who-grants -m <file>` |
| [By contributor — the methodologies they used](validation/report/contributor-methodology.md) | `freeports-validate granted-by <contributor>` |
| [By contributor — the files they vouched for](validation/report/contributor-file.md) | `freeports-validate granted-by -f <contributor>` |
| [By methodology — the files it covers](validation/report/methodology-file.md) | `freeports-validate granted-with <methodology>` |
| [By methodology — who adopted it](validation/report/methodology-contributor.md) | `freeports-validate granted-with -c <methodology>` |

## The tools

`requirements.txt` says how to install them, and `make venv` does it, into `venv/freeports-dev/`
inside this repository:

```sh
make venv FREEPORTS_DEV_PACKAGES=<folder of wheels, or index URL>
```

The freeports packages are not on a public index, so their source has to be said: as above, with the
variable of the same name, or as `dev.packages` in the configuration file. A folder of wheels is the
`dist/` an engine checkout builds with `make dist`; an index has to serve their dependencies too.
Once the environment is there the `Makefile` and the commit hook use it; without it they use the
commands on the `PATH`. `make requirements` rewrites the file from the versions installed where it
runs.

The `freeports` command comes with the engine's wheel, so `make venv` installs it with the rest. An
engine installed from its source has only the Python module: then run `make install-binary` in the
engine checkout, or install it from your distribution. `make doctor` says whether it is found.

The file says how the tools are installed. What the repository needs of them is `info.requires` in
`package.yaml`.

## What a commit here has to clear

`ci.yaml` at the root says how this repository is gated, and it is the only file to open to answer
that. `freeports-dev branch-class` says which class the branch you are on is in and the rule that
put it there — run it first whenever the hook does something you did not expect.

| Branch class | What happens |
|---|---|
| `prod` — `main`, `release/*` | a missed threshold, a failing suite, or a `validation_sha256` that moved without `info.version` **refuses the commit** |
| `dev` — the default | everything is measured and reported; nothing is refused |
| `off` — `experimental`, `wip/*` | the hook does nothing at all |

The hook runs one thing — `make pre-commit` on a `dev` branch, `make ci-full` on a `prod` one — so
what the gate consists of is decided in the `Makefile` and can grow without the hook being touched.
On a dev branch that is the linter, the per-page suite, three measurements, both report renderings
and the verdict; on a prod branch it is both suites and the grants re-resolved over the network as
well. Each is a target you can run on its own:

```sh
make test-fast        # the per-page suite, recorded as formats.single_page
make test-slow        # the whole-document suite, recorded as formats.integration
make coverage         # how many documents are tested, and how
make lint             # ruff's findings on content/, and the score out of ten
make doc-coverage     # public objects carrying a docstring
make ci-check         # the verdict table, and the exit status
```

**Only `make ci-check` and `make fingerprint` can refuse a commit.** Everything else measures and
records; the verdict reads what they wrote, together with `ci.yaml` and the class of the branch,
and is the one step that knows whether this branch enforces or reports.

`freeports-dev coverage` counts **documents**, not formats: a format with one `report.pdf` is one
document, and a format with several subdirectories is one document each. A document counts for
*integration* when it has an `out/` — that is, when a whole-document test exists at all — and for
*single page* when at least one of its pages carries all three of `<n>-pdf_blks.json`,
`<n>-txt_blks.json` and `<n>-results.json`. The two are kept apart because a repository can be
strong in one and weak in the other, and one number would hide it.

Seed a threshold in `ci.yaml` only at a figure you have measured. One set above the baseline
refuses the first commit made under it, and then it is the gate somebody switches off rather than
the code somebody fixes.

### What the last run found

<!-- freeports-dev:begin -->
<!-- Written by `freeports-dev ci-report`. Anything between the markers is replaced. -->

6 metrics, 6 gated: 3 pass, 1 below the minimum, 2 measured at another commit; branch dev → dev (thresholds are reported, not enforced; enforced: formats.single_page); ci-check: failing

*Generated by `freeports-dev ci-report`, and demonstrative: it shows what one run measured on one machine, not that the software is correct. To be sure of any line, re-run the command that measures it and `freeports-dev ci-check` yourself.* [What is gated here, and what refuses: the commit gate](https://docs.freeports.org/en/latest/guides/devops/the-gate.html).

| Metric | Measured | Minimum | Verdict |
| --- | ---: | ---: | --- |
| `tests.formats.integration` | 79.5 % | 86.0 % | below |
| `tests.formats.single_page` | 100.0 % | 100.0 % | pass |
| `docs.python` | 44.0 % | 18.0 % | pass |
| `lint.python` | 9.939 | 9.600 | pass |
| `grants.coverage` | 57.9 % | 100.0 % | stale |
| `grants.keys_online` | 100.0 % | 100.0 % | stale |

tests.formats.integration — 79.55 is under the minimum of 86.

grants.coverage, grants.keys_online — measured at 4284ac78, not at this one. Run `make ci` to take it again.

formats.integration — last run at f233d9e9, not at HEAD (7abf612c). Run `make test-slow`.

*pass* — measured, current, and at or above the minimum this repository asks for.

*below* — measured, and under that minimum.

*stale* — computed, but at a commit other than this one, so it describes other code.

<!-- freeports-dev:end -->

The same figures are written out two more ways beside it: [what each threshold is a threshold
*of*](ci/report/thresholds.md), and [where each figure comes from](ci/report/breakdown.md). There is
an [HTML page](ci/report/index.html) carrying all three as tabs, and `freeports-dev ci-report
--format json` is the model every one of them is drawn from.

### The fingerprint, and the version

`package.yaml` holds four fingerprints, each the hash of the hashes of a set of files, in
`LC_ALL=C` order, with the path inside each hashed line — so moving a file counts as much as
editing it:

| Field | Covers | Proposed bump when it moves |
|---|---|---|
| `sha256.content` | `content/` | patch |
| `sha256.metadata` | `metadata/` | patch |
| `sha256.tests` | `tests/formats/` | files only added: minor; any changed or removed: major |
| `info.validation_sha256` | every granted file | patch |

`sha256.tests` checks by hand with the same recipe as the others:

```sh
find tests/formats -type f | LC_ALL=C sort | xargs sha256sum | sha256sum    # equals sha256.tests
```

When a fingerprint moves, the commit hook says why it proposes the bump above and offers three
answers: the proposal, a version you write, or `info.version` kept as it is, which writes the new
fingerprints under it with a warning that it now covers two contents. With no terminal to answer on,
nothing is written: a `dev` branch warns and a `prod` branch refuses.
`freeports-dev fingerprint --propose` offers the same choice by hand. Which expected outputs were
added or changed comes from git; outside a repository a move of `sha256.tests` is proposed as a major.

`info.requires` names what this repository is written against, as `component.area` and
`MAJOR.MINOR`:

| Requirement | What it covers | Where the installed version is printed |
|---|---|---|
| `freeports.plugin` | what the code of a format sees of the engine | `freeports --version -v` |
| `freeports-dev.formats_repo` | the templates, the fixtures and the checks of the commit gate | `freeports-dev --version -v` |
| `freeports-validate.grants` | what a grant covers and how it is verified | `freeports-validate --version -v` |

A requirement is satisfied by the same major and at least that minor. The engine reads
`freeports.plugin`: when its own area does not satisfy it, it runs the repository with a warning.
The other two say which tools to install and are not checked at run time.

A run made with `freeports --record` keeps this repository's version, its declared fingerprints
and the ones computed from the files it actually used. When the two differ, the run used work this
version does not describe, and the record marks the repository `modified`. `freeports replay`
compares the fingerprints group by group, so keeping them current is what makes a run of this
repository traceable to a published version.

### Keeping all of it current

The commit hook refreshes both reports and adds what it rewrote to the commit being made, so the
published figures and the change that moved them arrive together. Two targets do the same by hand:

```sh
make ci-report          # the badges, the block above, the two pages and the HTML
make validation-report  # the grant badges, its block, and the six lookup pages
make validation         # that, plus check-grants and check-keys — the whole grant picture
```

Each is **one walk of the repository rendered many times**, never one walk per artefact: the grant
report resolves every methodology page from the configured sources, and doing that once per page
would fetch each of them nine times over for an answer that cannot have changed in between.

Neither report can refuse a commit, on any branch. A methodology page that could not be resolved
leaves the figures as they were and says so — a repository whose documentation server is down still
has to be committable, and a report rewritten to say "coverage --, check-grants failing" would be a
claim about somebody's web server written into tracked files. What may refuse is a *threshold*, and
that is `make ci-check`'s decision on a `prod` branch.
