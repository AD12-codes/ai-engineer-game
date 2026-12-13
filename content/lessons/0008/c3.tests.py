import json

from challenge import Document, ingest, load_manifest, to_document

KYC_TEXT = "Banks must  verify the identity of every customer.\r\n\r\n\r\nRecords are refreshed every two years."
LIMITS_TEXT = "The limit for a single mobile transfer is 100000 rupees."


def line(file, title="A title", source="https://example.com/x", **extra):
    return json.dumps({"file": file, "title": title, "source": source, **extra})


def test_load_manifest_keys_rows_by_file():
    """Each JSONL line becomes one entry, keyed by its file name, in file order."""
    text = line("kyc-2016.pdf", title="KYC", date="2016-02-25") + "\n" + line("limits.html", title="Limits") + "\n"
    got = load_manifest(text)
    assert list(got) == ["kyc-2016.pdf", "limits.html"], f"expected the two file names in order, got {list(got)!r}"
    assert got["kyc-2016.pdf"]["date"] == "2016-02-25", f"the value should be the whole row, got {got['kyc-2016.pdf']!r}"


def test_load_manifest_ignores_blank_lines():
    """Blank lines and a missing final newline do not break the manifest reader."""
    text = "\n" + line("a.html") + "\n\n   \n" + line("b.html")
    got = load_manifest(text)
    assert list(got) == ["a.html", "b.html"], f"expected ['a.html', 'b.html'], got {list(got)!r}"


def test_to_document_builds_every_field():
    """doc_id is the slug of the stem, the text is cleaned, title, source and date come from the manifest."""
    meta = {"file": "Master Direction (KYC) 2016.pdf", "title": "KYC", "source": "https://example.com/kyc", "date": "2016-02-25"}
    got = to_document(meta["file"], meta, {meta["file"]: KYC_TEXT})
    want = Document(
        doc_id="master-direction-kyc-2016",
        title="KYC",
        source="https://example.com/kyc",
        date="2016-02-25",
        text="Banks must verify the identity of every customer.\n\nRecords are refreshed every two years.",
    )
    assert got == want, f"expected {want!r}, got {got!r}"


def test_date_is_optional_but_title_is_not():
    """A manifest row without date gives date=None; one without title raises KeyError."""
    meta = {"file": "limits.html", "title": "Limits", "source": "https://example.com/limits"}
    got = to_document("limits.html", meta, {"limits.html": LIMITS_TEXT})
    assert got.date is None, f"expected date None, got {got.date!r}"
    try:
        to_document("limits.html", {"file": "limits.html", "source": "https://example.com/limits"}, {"limits.html": LIMITS_TEXT})
    except KeyError:
        pass
    else:
        raise AssertionError("a row with no title should raise KeyError: use meta['title'], not meta.get('title')")


def test_ingest_keeps_good_documents_in_order():
    """With nothing wrong, every manifest row becomes a document and nothing is skipped."""
    manifest = line("kyc-2016.pdf") + "\n" + line("limits.html") + "\n"
    docs, skipped = ingest(manifest, {"kyc-2016.pdf": KYC_TEXT, "limits.html": LIMITS_TEXT})
    assert [d.doc_id for d in docs] == ["kyc-2016", "limits"], f"expected both documents in manifest order, got {[d.doc_id for d in docs]!r}"
    assert skipped == [], f"expected no skips, got {skipped!r}"


def test_a_missing_file_is_skipped_and_the_run_continues():
    """A missing file adds a skip message, and the files after it are still processed."""
    manifest = line("gone.pdf") + "\n" + line("limits.html") + "\n"
    docs, skipped = ingest(manifest, {"limits.html": LIMITS_TEXT})
    assert [d.doc_id for d in docs] == ["limits"], f"limits.html comes after the bad file and must still be written, got {[d.doc_id for d in docs]!r}"
    assert skipped == ["skip gone.pdf: No such file: gone.pdf"], f"got {skipped!r}"


def test_an_unsupported_type_is_skipped_with_its_reason():
    """A .docx file is skipped with the ValueError's message."""
    docs, skipped = ingest(line("notes.docx") + "\n", {"notes.docx": LIMITS_TEXT})
    assert docs == [], f"expected no documents, got {docs!r}"
    assert skipped == ["skip notes.docx: unsupported file type: notes.docx"], f"got {skipped!r}"


def test_short_text_is_skipped_with_its_length():
    """A file whose cleaned text is under MIN_CHARS is skipped, counting characters after cleaning."""
    files = {"scan.pdf": "", "tiny.html": "  Page 1 of 1  \n\n\n"}
    docs, skipped = ingest(line("scan.pdf") + "\n" + line("tiny.html") + "\n", files)
    assert docs == [], f"expected no documents, got {docs!r}"
    want = ["skip scan.pdf: only 0 characters", "skip tiny.html: only 11 characters"]
    assert skipped == want, f"expected {want!r}, got {skipped!r}"


def test_a_bad_manifest_row_is_skipped_too():
    """A row with no title is skipped like any other failure, and good rows around it survive."""
    manifest = "\n".join([
        line("kyc-2016.pdf"),
        json.dumps({"file": "untitled.html", "source": "https://example.com/u"}),
        line("limits.html"),
    ])
    files = {"kyc-2016.pdf": KYC_TEXT, "untitled.html": LIMITS_TEXT, "limits.html": LIMITS_TEXT}
    docs, skipped = ingest(manifest, files)
    assert [d.doc_id for d in docs] == ["kyc-2016", "limits"], f"got {[d.doc_id for d in docs]!r}"
    assert len(skipped) == 1 and skipped[0].startswith("skip untitled.html: "), f"expected one skip for untitled.html, got {skipped!r}"
