from fastapi.testclient import TestClient
from sqlalchemy import func, select

from semantic_search.repositories.models import Embedding


def add_text(client, title="Đổi trả", body="Hỗ trợ trả hàng trong 7 ngày."):
    result = client.post("/api/assets/text", json={"title": title, "body": body})
    assert result.status_code == 201
    return result.json()["asset"]


def collection(client, kind="text"):
    return next(
        item for item in client.get("/api/workspace").json()["collections"] if item["kind"] == kind
    )


def index(client, kind="text"):
    return client.post(
        f"/api/index/{kind}", json={"revision": collection(client, kind)["revision"]}
    )


def search(client, **overrides):
    payload = {"mode": "text", "strategy": "dense", "query": "Tôi muốn trả hàng", **overrides}
    return client.post("/api/search", json=payload)


def test_full_text_flow(system):
    client, _, _ = system
    asset = add_text(client)
    assert search(client).status_code == 409
    built = index(client)
    assert built.status_code == 200
    assert built.json()["vectors"] == 1
    result = search(client).json()
    assert result["results"][0]["asset_id"] == asset["id"]
    assert result["results"][0]["snippet"] == asset["body"]
    assert result["results"][0]["score"] == 1
    assert result["dimension"] == 384
    assert result["aggregation"] == "max_chunk_score"


def test_duplicate_preserves_index(system):
    client, _, _ = system
    asset = add_text(client)
    index(client)
    duplicate = add_text(client)
    assert duplicate["id"] == asset["id"]
    assert collection(client)["revision"] == 1
    assert search(client).status_code == 200


def test_add_invalidates_only_own_modality(system, jpeg):
    client, _, _ = system
    add_text(client)
    index(client)
    client.post("/api/images/upload", data={"title": "Ảnh"}, files={"file": ("x.jpg", jpeg)})
    assert search(client).status_code == 200
    add_text(client, title="Giao hàng")
    assert search(client).json()["error"]["code"] == "index_stale"


def test_delete_cascades_vectors_and_requires_current_revision(system):
    client, app, _ = system
    asset = add_text(client)
    index(client)
    assert (
        client.request("DELETE", f"/api/assets/{asset['id']}", json={"revision": 0}).status_code
        == 409
    )
    assert (
        client.request("DELETE", f"/api/assets/{asset['id']}", json={"revision": 1}).status_code
        == 204
    )
    with app.state.repository.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Embedding)) == 0
    assert not client.get("/api/workspace").json()["assets"]


def test_image_description_and_similar_excludes_source(system, jpeg):
    client, _, _ = system
    first = client.post(
        "/api/images/upload", data={"title": "Đỏ"}, files={"file": ("x.jpg", jpeg)}
    ).json()["asset"]
    # FakeEncoder không decode; kiểm riêng sanitization thật trong test_images.py.
    second = client.post(
        "/api/images/upload", data={"title": "Khác"}, files={"file": ("x.jpg", jpeg + b"x")}
    ).json()["asset"]
    assert index(client, "image").status_code == 200
    assert search(client, mode="description", query="a red picture").json()["dimension"] == 512
    result = search(client, mode="similar", asset_id=first["id"]).json()
    assert [item["asset_id"] for item in result["results"]] == [second["id"]]
    assert result["candidate_vectors"] == result["candidate_assets"] == 1


def test_owner_isolation_all_read_write_paths(system, jpeg):
    client, app, _ = system
    text = add_text(client)
    image = client.post(
        "/api/images/upload", data={"title": "Ảnh"}, files={"file": ("x.jpg", jpeg)}
    ).json()["asset"]
    index(client)
    index(client, "image")
    from conftest import authenticate

    with TestClient(app, base_url="http://localhost") as outsider:
        authenticate(outsider, email="outsider@may.vn", name="Outsider")
        assert outsider.get("/api/workspace").json()["assets"] == []
        assert outsider.get(f"/api/assets/{image['id']}/image").status_code == 404
        assert (
            outsider.request(
                "DELETE", f"/api/assets/{text['id']}", json={"revision": 1}
            ).status_code
            == 404
        )
        assert search(outsider).status_code == 422
        own_image = outsider.post(
            "/api/images/upload", data={"title": "Của tôi"}, files={"file": ("y.jpg", jpeg)}
        ).json()["asset"]
        assert own_image["id"] != image["id"]
        index(outsider, "image")
        assert search(outsider, mode="similar", asset_id=image["id"]).status_code == 404


def test_index_concurrent_change_rolls_back(system):
    client, _, encoder = system
    add_text(client)
    index(client)
    encoder.on_index = lambda: add_text(client, title="Văn bản mới")
    assert index(client).status_code == 409
    assert collection(client)["indexed_revision"] == 1
    assert collection(client)["revision"] == 2


def test_search_checks_revision_after_inference(system):
    client, _, encoder = system
    add_text(client)
    index(client)
    encoder.on_query = lambda: add_text(client, title="Thay đổi trong lúc tìm")
    assert search(client).status_code == 409


def test_changed_model_requires_reindex(system):
    client, app, _ = system
    add_text(client)
    index(client)
    client_model = app.state.search.encoder
    original = client_model.status
    client_model.status = lambda: {
        **original(),
        "text": {"ready": True, "fingerprint": "new-model", "dimension": 384},
    }
    assert search(client).json()["error"]["code"] == "index_stale"


def test_unavailable_model_never_returns_fake_results(system):
    client, _, encoder = system
    add_text(client)
    encoder.ready = False
    assert index(client).status_code == 503
    assert search(client).status_code == 503


def test_empty_collection_and_blank_query(system):
    client, _, _ = system
    assert search(client).status_code == 422
    add_text(client)
    index(client)
    assert search(client, query="   ").status_code == 422


def test_invalid_vector_does_not_replace_old_index(system):
    client, _, encoder = system
    add_text(client)
    index(client)
    original = encoder.index

    def broken(kind, assets):
        entries = original(kind, assets)
        entries[0]["vector"] = [1, 0]
        return entries

    encoder.index = broken
    assert index(client).status_code == 503
    assert search(client).status_code == 200


def test_missing_asset_vector_rejects_incomplete_index(system):
    client, _, encoder = system
    add_text(client)
    encoder.index = lambda *args: []
    assert index(client).status_code == 503
    assert collection(client)["indexed_revision"] == -1


def test_body_origin_and_unknown_fields(system):
    client, _, _ = system
    assert (
        client.post("/api/seed", json={}, headers={"Origin": "https://evil.example"}).status_code
        == 403
    )
    assert client.post("/api/seed", content=b"x" * 65537).status_code == 413
    assert (
        client.post(
            "/api/assets/text", json={"title": "X", "body": "Y", "owner_id": "other"}
        ).status_code
        == 422
    )
    assert search(client, min_score=2).status_code == 422
    assert search(client, top_k=0).status_code == 422


def test_cookie_and_metadata_headers(system):
    client, _, _ = system
    assert "semantic_search_session" in client.cookies
    response = client.get("/api/workspace")
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert len(response.headers["x-request-id"]) == 32


def test_capacity_and_upload_service_boundary(system):
    client, app, _ = system
    for number in range(40):
        add_text(client, title=str(number))
    assert client.post("/api/assets/text", json={"title": "41", "body": "đầy"}).status_code == 409
    assert (
        client.post(
            "/api/images/upload", data={"title": ""}, files={"file": ("x.jpg", b"x")}
        ).status_code
        == 422
    )
