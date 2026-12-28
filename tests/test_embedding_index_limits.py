from unittest.mock import Mock

from graphician.analysis.semsearch import EmbeddingIndex


def test_nonpositive_limit_skips_query_embedding():
    index = EmbeddingIndex()
    index._initialized = True
    index._model = Mock()
    index._model.encode.return_value.tolist.return_value = [1.0]
    index._embeddings = {0: [1.0], 1: [0.5]}

    assert index.search("example", limit=0) == []
    assert index.search("example", limit=-1) == []
    index._model.encode.assert_not_called()
    assert index.search("example", limit=1) == [(0, 1.0)]
