---
name: download-provenance
description: "How to keep a file downloaded from outside the system: its own directory, and a README.md recording where it came from, why it was needed, when it arrived, and the exact commands that would fetch it again. Use whenever you download, fetch, clone, export, or otherwise retrieve a file from outside this system and keep it on disk, including reference data, annotations, gene sets, model weights, chains, tables, documents and cloned repositories. Also use when you find a kept download that has no such record."
---

# Record a download where it lands

A downloaded file carries no origin in its bytes. Whoever reads it later, including
you in another session, can tell what it is only from what you write beside it.

The architecture requires this: ARC-E28 to ARC-E34 in
`docs/agent_architecture_spec.md`. This skill is how to meet them.

## What counts

* DLP-S01: Treat any file you retrieve from outside this system and keep on disk as
  a download: reference data, annotations, gene sets, model weights, liftover
  chains, tables, documents, and cloned or exported repositories.
* DLP-S02: Do not treat software an image installs from its definition file as a
  download. The definition and the lock record it.
* DLP-S03: Do not treat a file delivered to the project by a collaborator as a
  download. It is source data, recorded as the contract requires.
* DLP-S04: Treat a file you fetched to read and did not keep as no download at all.
  Nothing is recorded because nothing was kept.

## The directory

* DLP-D01: Put each download in a directory of its own.
* DLP-D02: Put one download in one directory. A second download is a second
  directory with its own record.
* DLP-D03: Name the directory for what it holds and which release, never for a date
  and never `latest` or `current`.

## The record

* DLP-R01: Write `README.md` in that directory.
* DLP-R02: State where the file came from: the URL, repository, accession, or
  service, exactly enough to return to it.
* DLP-R03: State why it was needed: which project, which step or question, and what
  it is used for.
* DLP-R04: State the date it was downloaded.
* DLP-R05: State the exact commands that would fetch it again, runnable as written.
* DLP-R06: State what arrived: each file, its size, and its SHA-256.
* DLP-R07: Write the record in the same action that downloads the file. Do not leave
  it for later in the session, and do not leave it for another session.
* DLP-R08: When a store defines its own machine-readable record of the same facts,
  write that record and have `README.md` name it rather than restate it. The
  Vincent lab reference store's `BUILD.yaml` is one; a project directory that already keeps a
  `provenance.yaml` is another.

* DLP-R09: When a directory under a references or data root holds material this
  project wrote rather than fetched, say so in its `README.md` in those words: "not a
  download". A curated record, a request, an inventory and any document authored here
  are not downloads, and the phrase is what tells a reader, and the Meta-Agent's sweep,
  that the directory was considered rather than overlooked.
* DLP-R10: When such a file sits loose at the root of a references directory, name the
  file in that root's `README.md` beside the same phrase.

## Using a download

* DLP-U01: Do not declare, pin, or cite a downloaded file that no record describes.
* DLP-U02: When you find a kept download with no record, say so where your rules
  send a finding. Write the record if you know the facts first-hand; reconstruct
  nothing you would be guessing.
* DLP-U03: When a download replaces an earlier one, leave the earlier directory and
  its record in place, and say in the new record which one it supersedes.
