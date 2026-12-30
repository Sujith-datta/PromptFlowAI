"""Multilingual E5 on CPU. Vectors are normalized, scored by inner product."""

from app.services.models import check


class Embedder:
    def __init__(self, models):
        self.models = models
        self.close()

    def close(self):
        self.net = self.tokenizer = None

    def encode(self, text, stop, query=False):
        import numpy as np

        if self.net is None:
            from tokenizers import Tokenizer
            import onnxruntime as ort

            folder = self.models.validated("Memory", stop)
            self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
            self.tokenizer.enable_truncation(max_length=256)
            opts = ort.SessionOptions()
            opts.intra_op_num_threads = 2
            opts.inter_op_num_threads = 1
            self.net = ort.InferenceSession(
                str(next(folder.glob("model_qint8*.onnx"))),
                opts,
                providers=["CPUExecutionProvider"],
            )
        check(stop)
        tokens = self.tokenizer.encode(("query: " if query else "passage: ") + text)
        vals = {
            "input_ids": tokens.ids,
            "attention_mask": tokens.attention_mask,
            "token_type_ids": tokens.type_ids,
        }
        inputs = {
            i.name: np.asarray([vals[i.name]], dtype=np.int64)
            for i in self.net.get_inputs()
        }
        hidden = self.net.run(None, inputs)[0][0]
        pooled = hidden[np.asarray(tokens.attention_mask, dtype=bool)].mean(axis=0)
        check(stop)
        return (pooled / max(np.linalg.norm(pooled), 1e-8)).astype("<f4")


def rank(query, items, now):
    import numpy as np

    scored = []
    for note, raw, stamp, rating in items:
        vec = np.frombuffer(raw, dtype="<f4")
        if vec.shape != query.shape:
            continue
        relevance = float(query @ vec)
        if relevance < 0.84 or rating < 0:
            continue
        recency = 1 / (1 + max(0, now - stamp) / 2592000)
        scored.append((relevance + 0.015 * recency + 0.01 * rating, note))
    return [s for _, s in sorted(scored, reverse=True)[:2]]
