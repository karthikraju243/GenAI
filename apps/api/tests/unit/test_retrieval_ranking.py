from app.services.retrieval_service import _cosine_similarity


def test_cosine_similarity_orders_vectors() -> None:
    query = [1.0, 0.0, 0.0]
    close = [0.9, 0.1, 0.0]
    far = [0.0, 1.0, 0.0]
    assert _cosine_similarity(query, close) > _cosine_similarity(query, far)
