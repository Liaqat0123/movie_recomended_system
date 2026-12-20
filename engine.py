"""Recommendation + TMDB logic (runs inside the Streamlit app, no separate server)."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

import numpy as np
import requests
import scipy.sparse as sp

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TMDB_BASE = "https://api.themoviedb.org/3"
IMG = "https://image.tmdb.org/t/p/w500"
API_KEY = os.getenv("TMDB_API_KEY", "")
_session = requests.Session()


def configure(api_key: str):
    global API_KEY
    API_KEY = api_key


# ---------------------------------------------------------------- TMDB
def tmdb_get(path: str, **params):
    if not API_KEY:
        raise RuntimeError("TMDB_API_KEY is missing (add it in Streamlit Secrets).")
    params["api_key"] = API_KEY
    r = _session.get(f"{TMDB_BASE}{path}", params=params, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"TMDB error {r.status_code}")
    return r.json()


def img(path):
    return f"{IMG}{path}" if path else None


def card(m: dict) -> dict:
    return {
        "tmdb_id": int(m["id"]),
        "title": m.get("title") or m.get("name") or "",
        "poster_url": img(m.get("poster_path")),
        "release_date": m.get("release_date"),
        "vote_average": m.get("vote_average"),
    }


def cards(results, limit=20):
    return [card(m) for m in (results or [])[:limit]]


def details(movie_id: int) -> dict:
    d = tmdb_get(f"/movie/{movie_id}", language="en-US")
    return {
        "tmdb_id": int(d["id"]),
        "title": d.get("title") or "",
        "overview": d.get("overview"),
        "release_date": d.get("release_date"),
        "poster_url": img(d.get("poster_path")),
        "backdrop_url": img(d.get("backdrop_path")),
        "genres": d.get("genres") or [],
        "vote_average": d.get("vote_average"),
        "runtime": d.get("runtime"),
        "tagline": d.get("tagline"),
    }


def home(category="popular", limit=24):
    if category == "trending":
        data = tmdb_get("/trending/movie/day", language="en-US")
    elif category in {"popular", "top_rated", "upcoming", "now_playing"}:
        data = tmdb_get(f"/movie/{category}", language="en-US", page=1)
    else:
        raise ValueError("Invalid category")
    return cards(data.get("results"), limit)


def search(query: str):
    return tmdb_get(
        "/search/movie", query=query, include_adult="false", language="en-US", page=1
    )


def genre_recs(movie_id: int, limit=18):
    d = details(movie_id)
    if not d["genres"]:
        return []
    data = tmdb_get(
        "/discover/movie",
        with_genres=d["genres"][0]["id"],
        language="en-US",
        sort_by="popularity.desc",
        page=1,
    )
    return [c for c in cards(data.get("results"), limit) if c["tmdb_id"] != movie_id]


# ------------------------------------------------------------- TF-IDF model
@lru_cache(maxsize=1)
def load_model():
    with open(os.path.join(BASE_DIR, "titles.json"), encoding="utf-8") as f:
        titles = json.load(f)
    with open(os.path.join(BASE_DIR, "title_index.json"), encoding="utf-8") as f:
        index = {k: int(v) for k, v in json.load(f).items()}
    matrix = sp.load_npz(os.path.join(BASE_DIR, "tfidf_matrix.npz")).tocsr()
    return titles, index, matrix


def tfidf_titles(title: str, top_n=10):
    titles, index, matrix = load_model()
    idx = index.get(str(title).strip().lower())
    if idx is None:
        return []
    scores = (matrix @ matrix[idx].T).toarray().ravel()
    out = []
    for i in np.argsort(-scores):
        if int(i) == idx:
            continue
        out.append((titles[int(i)], float(scores[int(i)])))
        if len(out) >= top_n:
            break
    return out


def _poster_for_title(title: str):
    try:
        res = search(title).get("results", [])
        return card(res[0]) if res else None
    except Exception:
        return None


def bundle(query: str, tfidf_top_n=12, genre_limit=12):
    res = search(query).get("results", [])
    if not res:
        raise RuntimeError(f"No movie found for: {query}")
    d = details(int(res[0]["id"]))

    recs = tfidf_titles(d["title"], tfidf_top_n) or tfidf_titles(query, tfidf_top_n)
    with ThreadPoolExecutor(max_workers=8) as ex:
        found = list(ex.map(_poster_for_title, [t for t, _ in recs]))
    tfidf_items = [
        {"title": t, "score": s, "tmdb": c} for (t, s), c in zip(recs, found)
    ]
    return {
        "query": query,
        "movie_details": d,
        "tfidf_recommendations": tfidf_items,
        "genre_recommendations": genre_recs(d["tmdb_id"], genre_limit + 1)[:genre_limit],
    }
