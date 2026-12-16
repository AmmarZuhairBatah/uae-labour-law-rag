"""Embed every article once and save data/vectors.npy (rows match data/articles.json)."""
import numpy as np

from rag.retrieve import DATA, article_text, embed, load_articles

if __name__ == "__main__":
    arts = load_articles()
    vecs = embed([article_text(a) for a in arts])
    np.save(DATA / "vectors.npy", vecs)
    print(f"OK {len(arts)} articles -> data/vectors.npy {vecs.shape}")
