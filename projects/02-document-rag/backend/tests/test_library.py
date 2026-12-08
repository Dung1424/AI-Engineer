from io import BytesIO

import pytest
from conftest import ask, build, upload
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from document_rag.main import create_app


def test_upload_chunk_offsets_and_duplicate_does_not_stale_index(client):
    text = "# Quy định\n" + "Được đổi trả trong 7 ngày.\n" * 100
    first = upload(client, text=text).json()["document"]
    assert first["chunk_count"] > 1
    for chunk in first["chunks"]:
        assert first["pages"][chunk["page"] - 1][chunk["start"] : chunk["end"]] == chunk["text"]
    build(client)
    revision = client.get("/api/v1/workspace").json()["corpus_revision"]
    repeated = upload(client, text=text).json()
    assert repeated["duplicate"] is True and repeated["document"]["id"] == first["id"]
    status = client.get("/api/v1/workspace").json()
    assert status["corpus_revision"] == revision and status["index"]["state"] == "ready"


@pytest.mark.parametrize(
    "name,data",
    [
        ("bad.exe", b"plain text"),
        ("empty.txt", b"  "),
        ("bad.txt", b"\xff\xff"),
        ("binary.md", b"abc\x00def"),
        ("broken.pdf", b"not a pdf"),
    ],
)
def test_reject_invalid_documents(client, name, data):
    response = client.post("/api/v1/documents/upload", files={"file": (name, data)})
    assert response.status_code == 422
    assert client.get("/api/v1/documents").json()["items"] == []


def test_reject_file_size_and_origin(client):
    response = client.post(
        "/api/v1/documents/upload", files={"file": ("large.txt", b"x" * (3 * 1024 * 1024 + 1))}
    )
    assert response.status_code == 422
    assert (
        client.post(
            "/api/v1/samples", json={}, headers={"Origin": "https://evil.example"}
        ).status_code
        == 403
    )


def make_pdf(text=None, encrypted=False):
    writer = PdfWriter()
    page = writer.add_blank_page(width=300, height=300)
    if text:
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})}
        )
        stream = DecodedStreamObject()
        stream.set_data(f"BT /F1 12 Tf 20 250 Td ({text}) Tj ET".encode())
        page[NameObject("/Contents")] = writer._add_object(stream)
    if encrypted:
        writer.encrypt("test-password")
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def test_pdf_with_text_keeps_page_number(client):
    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("guide.pdf", make_pdf("Returns within seven days."))},
    )
    assert response.status_code == 201, response.text
    document = response.json()["document"]
    assert "Returns within seven days." in document["pages"][0]
    assert document["chunks"][0]["page"] == 1


@pytest.mark.parametrize("data", [make_pdf(), make_pdf("Secret", encrypted=True)])
def test_scanned_or_encrypted_pdf_is_not_silently_accepted(client, data):
    assert (
        client.post("/api/v1/documents/upload", files={"file": ("file.pdf", data)}).status_code
        == 422
    )


def test_upload_delete_require_reindex_and_erase_used_history(client, indexed):
    answer = ask(client).json()
    question_id = answer["id"]
    assert answer["citations"]
    assert client.delete("/api/v1/documents/" + indexed["id"]).status_code == 204
    assert client.get("/api/v1/questions/" + question_id).status_code == 404
    assert client.get("/api/v1/workspace").json()["index"]["state"] == "stale"
    assert ask(client, request_id="after-delete-001").status_code == 409
    assert client.post("/api/v1/indexes", json={"backend": "tfidf"}).status_code == 422


def test_workspace_isolation(settings, client, indexed):
    question = ask(client).json()["id"]
    with TestClient(create_app(settings), base_url="http://localhost") as other:
        assert other.get("/api/v1/documents").json()["items"] == []
        for method, path in [
            ("GET", "documents/" + indexed["id"]),
            ("DELETE", "documents/" + indexed["id"]),
            ("GET", "questions/" + question),
            ("DELETE", "questions/" + question),
        ]:
            assert other.request(method, "/api/v1/" + path).status_code == 404
        own = upload(
            other, name="other.md", text="Quy định riêng của người khác về việc đổi trả."
        ).json()["document"]
        build(other)
        assert ask(other, document_ids=[indexed["id"]]).status_code == 404
        assert own["id"] != indexed["id"]


def test_sample_import_is_idempotent_and_scoped(client):
    assert client.post("/api/v1/samples", json={}).status_code == 200
    revision = client.get("/api/v1/workspace").json()["corpus_revision"]
    repeated = client.post("/api/v1/samples", json={}).json()
    assert len(repeated["documents"]) == 8 and all(
        row["duplicate"] for row in repeated["documents"]
    )
    assert client.get("/api/v1/workspace").json()["corpus_revision"] == revision
