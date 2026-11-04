#!/usr/bin/env python3
"""Self-test for download_records.py.

What it pins is the shape of the real failures of 2026-10-08: a 6.8 MB liftover
chain kept loose in a project's `references/` with no record anywhere beside it,
and, in the first version of this check, 91 findings for one copied tree because
every subdirectory was asked for a record of its own.

    python3 /workspace/tools/test_download_records.py
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import download_records as dr

FAILED = []


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


def names(found, root):
    return sorted(str(d.relative_to(root)) for d, _ in found)


def a_store(root, loose=True, tree=True, unrecorded=True, build=True, pair=False,
            pair_readme=""):
    """A store laid out the way the real ones are, with the parts each case needs."""
    (root / "README.md").write_text("# The store\n\nThe layout and the rules.\n")
    if loose:
        (root / "canFam3ToGCF.over.chain.gz").write_bytes(b"\x1f\x8b")
    if tree:
        # One copied tree, recorded at its top; its subdirectories are the same download.
        (root / "lab_pipeline" / "pipeline" / "colabfold").mkdir(parents=True)
        (root / "lab_pipeline" / "README.md").write_text(
            "Copied from https://example.org/lab/pipeline on 2026-09-30 with "
            "`rsync -a host:/lab/pipeline .` because the campaign needs its QC cuts.\n")
        (root / "lab_pipeline" / "manifest.tsv").write_text("a\tb\n")
        (root / "lab_pipeline" / "pipeline" / "colabfold" / "run.sh").write_text("#!/bin/sh\n")
    if unrecorded:
        (root / "curated" / "set_a" / "part").mkdir(parents=True)
        (root / "curated" / "table.tsv").write_text("x\n")
        (root / "curated" / "set_a" / "part" / "more.tsv").write_text("y\n")
    if build:
        where = root / "homo_sapiens" / "GRCh38" / "annotation" / "ensembl-110"
        where.mkdir(parents=True)
        (where / "genes.gtf.gz").write_bytes(b"\x1f\x8b")
        (where / "BUILD.yaml").write_text(
            "source: https://ftp.ensembl.org/pub/release-110/gtf\n"
            "date: 2026-08-01\nwhy: Brudno step 09 needs gene models\n"
            "commands: wget https://ftp.ensembl.org/pub/release-110/gtf/genes.gtf.gz\n")
    if pair:
        (root / "msigdb").mkdir()
        (root / "msigdb" / "hallmark.rds").write_bytes(b"x")
        (root / "msigdb" / "provenance.yaml").write_text("file: hallmark.rds\nsha256: abc\n")
        (root / "msigdb" / "README.md").write_text(pair_readme)


def main():
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        a_store(root)
        found = dr.check(root)
        got = names(found, root)
        expect(got == [".", "curated"],
               f"the loose file and the unrecorded tree, nothing else: {got}")
        expect(any("canFam3ToGCF.over.chain.gz" in m for _, ms in found for m in ms),
               "the file kept loose in the root is named")
        expect(not any("lab_pipeline" in n for n in got),
               "a record at the top of a copied tree covers its subdirectories")
        expect(not any("set_a" in n or "part" in n for n in got),
               "an unrecorded tree is reported once at its top, not at every level")
        expect(not any("ensembl-110" in n for n in got),
               "a BUILD.yaml satisfies the record, read from its keys")

    # The root's own README states the convention and covers no child download.
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        a_store(root, loose=False, tree=False, build=False)
        expect(names(dr.check(root), root) == ["curated"],
               "a child with no record of its own is not covered by the root's README")

    # A README beside a provenance.yaml: a fact stated in either one is stated.
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        a_store(root, loose=False, tree=False, unrecorded=False, build=False, pair=True,
                pair_readme="Fetched 2026-09-18 from https://www.gsea-msigdb.org for "
                            "step 09's scoring.\n")
        expect(dr.check(root) == [],
               "two records together are read as one: a fact in either counts")

    # Why a download was needed is prose. It is never reported as missing.
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        a_store(root, loose=False, tree=False, unrecorded=False, build=False, pair=True,
                pair_readme="Fetched 2026-09-18 from https://www.gsea-msigdb.org\n")
        found = dr.check(root)
        expect(not any("reason" in m for _, ms in found for m in ms),
               "why a download was needed is never reported as missing: it is prose")

    # A record that names no source or date is reported, with what it does not state.
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        a_store(root, loose=False, tree=False, unrecorded=False, build=False, pair=True,
                pair_readme="The hallmark gene sets we use for scoring.\n")
        found = dr.check(root)
        missing = [m for _, ms in found for m in ms]
        expect(names(found, root) == ["msigdb"]
               and any("date not stated" in m for m in missing)
               and any("source not stated" in m for m in missing),
               f"a record with neither a source nor a date is reported: {missing}")

    # A record that says the directory holds "not a download" is taken at its word,
    # and a loose file the root's README names and declares is passed over. This is
    # what the Binder project wrote for its curated records and its request list, and
    # what the first version of the check kept reporting.
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        a_store(root, loose=False, tree=False, unrecorded=False, build=False)
        (root / "README.md").write_text(
            "# The store\n\n## Written by this project: not downloads\n\n"
            "- `retrieval_requests.yaml` is a project document that drives a download, "
            "not a download itself.\n")
        (root / "retrieval_requests.yaml").write_text("records: []\n")
        (root / "curated").mkdir()
        (root / "curated" / "record.yaml").write_text("assertion: x\n")
        (root / "curated" / "README.md").write_text(
            "These are curated records this project wrote. They are not downloads, so "
            "the download-provenance rule does not reach them.\n")
        expect(dr.check(root) == [],
               "a declared non-download is passed over, directory and loose file alike")

        # The declaration has to be written. A record without it is still checked.
        (root / "curated" / "README.md").write_text("Curated records this project keeps.\n")
        expect(names(dr.check(root), root) == ["curated"],
               "without the phrase, the same directory is reported again")

    # A root that does not exist is not an empty result.
    expect(dr.check(pathlib.Path("/nowhere/at/all")) is None,
           "a root that cannot be read is distinguished from one with nothing wrong")

    print(f"\n{len(FAILED)} failure(s)" if FAILED else "\nall checks passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
