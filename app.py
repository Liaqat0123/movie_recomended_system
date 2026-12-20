import html
import os

import streamlit as st

import engine

# =====================================================================
# CONFIG
# =====================================================================
APP_NAME = "CineMatch"

# TMDB key: Streamlit Secrets (cloud) or environment variable (local)
try:
    engine.configure(st.secrets["TMDB_API_KEY"])
except Exception:  # noqa: BLE001
    engine.configure(os.getenv("TMDB_API_KEY", ""))

TMDB_IMG = "https://image.tmdb.org/t/p/w500"

CATEGORIES = {
    "🔥 Trending": "trending",
    "⭐ Popular": "popular",
    "🏆 Top Rated": "top_rated",
    "🎞️ Now Playing": "now_playing",
    "🗓️ Upcoming": "upcoming",
}

st.set_page_config(
    page_title=f"{APP_NAME} · Movie Recommender",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# =====================================================================
# STYLES
# =====================================================================
st.markdown(
    """
<style>
#MainMenu, footer, [data-testid="stSidebar"], [data-testid="collapsedControl"] {display:none !important;}
header[data-testid="stHeader"] {background: transparent;}
.block-container {max-width: 1320px; padding-top: 1.2rem; padding-bottom: 3rem;}

/* ---------- navbar ---------- */
.nav {display:flex; align-items:center; justify-content:space-between; padding:6px 0 18px;
      border-bottom:1px solid rgba(255,255,255,.08); margin-bottom:22px;}
.logo {font-size:1.55rem; font-weight:800; letter-spacing:.3px; color:#fff !important; text-decoration:none !important;}
.logo span {color:#e50914;}
.nav-sub {color:#9aa3b2; font-size:.9rem;}

/* ---------- home banner ---------- */
.banner {border-radius:20px; padding:38px 34px; margin-bottom:18px;
         background: radial-gradient(1200px 300px at 0% 0%, rgba(229,9,20,.35), transparent 60%),
                     linear-gradient(135deg,#171b26,#0f121a);
         border:1px solid rgba(255,255,255,.07);}
.banner h1 {margin:0 0 6px; font-size:2.1rem; font-weight:800; color:#fff;}
.banner p {margin:0; color:#aab2c0; font-size:1.02rem;}

/* ---------- section titles ---------- */
.sec {font-size:1.25rem; font-weight:700; margin:26px 0 12px; color:#fff;}
.sec small {color:#8b94a5; font-weight:400; font-size:.85rem; margin-left:8px;}

/* ---------- movie grid ---------- */
.grid {display:grid; grid-template-columns:repeat(auto-fill,minmax(168px,1fr)); gap:18px;}
.card {display:block; text-decoration:none !important; color:inherit !important;
       background:#141821; border:1px solid rgba(255,255,255,.06); border-radius:14px;
       overflow:hidden; transition:transform .18s ease, box-shadow .18s ease, border-color .18s;}
.card:hover {transform:translateY(-5px); border-color:rgba(229,9,20,.6);
             box-shadow:0 12px 28px rgba(0,0,0,.5);}
.poster {position:relative; aspect-ratio:2/3; background:#1c2130;}
.poster img {width:100%; height:100%; object-fit:cover; display:block;}
.noposter {display:flex; align-items:center; justify-content:center; height:100%; font-size:2.4rem; color:#475069;}
.badge {position:absolute; top:8px; left:8px; background:rgba(0,0,0,.78); color:#ffc83d;
        font-weight:700; font-size:.78rem; padding:3px 8px; border-radius:20px;}
.info {padding:10px 12px 12px;}
.t {font-size:.9rem; font-weight:600; color:#f1f3f8; line-height:1.2rem; height:2.4rem; overflow:hidden;}
.y {font-size:.78rem; color:#8b94a5; margin-top:4px;}

/* ---------- details hero ---------- */
.hero {position:relative; display:flex; gap:30px; padding:34px; border-radius:22px; overflow:hidden;
       border:1px solid rgba(255,255,255,.08); background-size:cover; background-position:center top;}
.hero-poster {width:260px; min-width:260px; border-radius:14px; box-shadow:0 18px 40px rgba(0,0,0,.6);
              align-self:flex-start;}
.hero-info h1 {margin:0 0 8px; font-size:2.3rem; font-weight:800; color:#fff; line-height:1.15;}
.meta {color:#cfd5e1; font-size:.95rem; margin-bottom:12px;}
.meta b {color:#ffc83d;}
.chips {display:flex; flex-wrap:wrap; gap:8px; margin-bottom:16px;}
.chip {background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.18); color:#fff;
       padding:4px 12px; border-radius:20px; font-size:.82rem;}
.tagline {font-style:italic; color:#b9c0cf; margin-bottom:10px;}
.overview {color:#e6e9f0; line-height:1.65; font-size:1.02rem; max-width:820px;}
.back {display:inline-block; margin-bottom:14px; color:#cfd5e1 !important; text-decoration:none !important;
       font-size:.92rem; padding:6px 14px; border-radius:20px; border:1px solid rgba(255,255,255,.15);}
.back:hover {border-color:#e50914; color:#fff !important;}

/* ---------- misc ---------- */
.empty {text-align:center; padding:50px 10px; color:#8b94a5;}
.foot {margin-top:50px; padding-top:18px; border-top:1px solid rgba(255,255,255,.08);
       color:#6f788a; font-size:.8rem; text-align:center; line-height:1.6;}
@media (max-width: 800px) {
  .hero {flex-direction:column; padding:20px;}
  .hero-poster {width:170px; min-width:170px;}
  .hero-info h1 {font-size:1.6rem;}
  .banner {padding:24px 20px;} .banner h1 {font-size:1.5rem;}
  .grid {grid-template-columns:repeat(auto-fill,minmax(135px,1fr)); gap:12px;}
  .nav-sub {display:none;}
}
</style>
""",
    unsafe_allow_html=True,
)


# =====================================================================
# API HELPERS  (errors are raised inside the cached fn so they are NOT cached)
# =====================================================================
@st.cache_data(ttl=600, show_spinner=False)
def _fetch(path: str, params: tuple):
    p = dict(params)
    if path == "/home":
        return engine.home(p.get("category", "popular"), int(p.get("limit", 24)))
    if path == "/tmdb/search":
        return engine.search(p["query"])
    if path.startswith("/movie/id/"):
        return engine.details(int(path.rsplit("/", 1)[1]))
    if path == "/movie/search":
        return engine.bundle(
            p["query"], int(p.get("tfidf_top_n", 12)), int(p.get("genre_limit", 12))
        )
    if path == "/recommend/genre":
        return engine.genre_recs(int(p["tmdb_id"]), int(p.get("limit", 18)))
    raise ValueError(f"Unknown route {path}")


def api(path: str, **params):
    """Returns (data, error_message)."""
    try:
        return _fetch(path, tuple(sorted(params.items()))), None
    except Exception as e:  # noqa: BLE001
        return None, str(e)


def friendly_error(err: str):
    st.error(
        "😕 Something went wrong while loading movies. Please check your internet / TMDB "
        "key and press **Retry**."
    )
    with st.expander("Technical details"):
        st.code(err)
    if st.button("🔄 Retry"):
        st.cache_data.clear()
        st.rerun()


# =====================================================================
# UI HELPERS
# =====================================================================
def card_html(m: dict) -> str:
    tid = m.get("tmdb_id")
    if not tid:
        return ""
    title = html.escape(m.get("title") or "Untitled")
    poster = m.get("poster_url")
    year = (m.get("release_date") or "")[:4]
    try:
        rating = float(m.get("vote_average") or 0)
    except (TypeError, ValueError):
        rating = 0
    img = (
        f'<img src="{poster}" loading="lazy" alt="{title}">'
        if poster
        else '<div class="noposter">🎬</div>'
    )
    badge = f'<span class="badge">★ {rating:.1f}</span>' if rating > 0 else ""
    return (
        f'<a class="card" href="?view=details&id={int(tid)}" target="_self">'
        f'<div class="poster">{img}{badge}</div>'
        f'<div class="info"><div class="t">{title}</div><div class="y">{year}</div></div></a>'
    )


def grid(cards: list[dict]):
    items = "".join(card_html(c) for c in cards)
    if not items:
        st.markdown(
            "<div class='empty'>🎞️ Nothing to show here yet.</div>",
            unsafe_allow_html=True,
        )
        return
    st.markdown(f"<div class='grid'>{items}</div>", unsafe_allow_html=True)


def section(title: str, sub: str = ""):
    s = f"<small>{html.escape(sub)}</small>" if sub else ""
    st.markdown(f"<div class='sec'>{html.escape(title)}{s}</div>", unsafe_allow_html=True)


def tmdb_results_to_cards(data) -> list[dict]:
    out = []
    items = data.get("results", []) if isinstance(data, dict) else (data or [])
    for m in items:
        tid = m.get("id") or m.get("tmdb_id")
        title = (m.get("title") or "").strip()
        if not tid or not title:
            continue
        pp = m.get("poster_path")
        out.append(
            {
                "tmdb_id": int(tid),
                "title": title,
                "poster_url": f"{TMDB_IMG}{pp}" if pp else m.get("poster_url"),
                "release_date": m.get("release_date"),
                "vote_average": m.get("vote_average"),
            }
        )
    return out


def tfidf_to_cards(items) -> list[dict]:
    cards = []
    for x in items or []:
        t = x.get("tmdb") or {}
        if t.get("tmdb_id"):
            cards.append(
                {
                    "tmdb_id": t["tmdb_id"],
                    "title": t.get("title") or x.get("title"),
                    "poster_url": t.get("poster_url"),
                    "release_date": t.get("release_date"),
                    "vote_average": t.get("vote_average"),
                }
            )
    return cards


# =====================================================================
# NAVBAR + SEARCH (shown on every page)
# =====================================================================
st.markdown(
    f"""
<div class="nav">
  <a class="logo" href="?" target="_self">🎬 Cine<span>Match</span></a>
  <span class="nav-sub">Discover movies you'll love</span>
</div>
""",
    unsafe_allow_html=True,
)

typed = st.text_input(
    "Search",
    placeholder="🔍  Search any movie — try “Inception”, “Batman”, “Toy Story”…",
    label_visibility="collapsed",
).strip()

view = st.query_params.get("view", "home")
movie_id = st.query_params.get("id")

# =====================================================================
# PAGE: SEARCH RESULTS
# =====================================================================
if typed:
    if len(typed) < 2:
        st.caption("Type at least 2 characters to search.")
    else:
        with st.spinner("Searching…"):
            data, err = api("/tmdb/search", query=typed)
        if err:
            friendly_error(err)
        else:
            cards = tmdb_results_to_cards(data)[:30]
            section(f"Results for “{typed}”", f"{len(cards)} movies")
            if cards:
                grid(cards)
            else:
                st.markdown(
                    "<div class='empty'>😶 No movies found. Try a different keyword.</div>",
                    unsafe_allow_html=True,
                )

# =====================================================================
# PAGE: DETAILS
# =====================================================================
elif view == "details" and movie_id and str(movie_id).isdigit():
    st.markdown(
        '<a class="back" href="?" target="_self">← Back to Home</a>',
        unsafe_allow_html=True,
    )

    with st.spinner("Loading movie…"):
        d, err = api(f"/movie/id/{int(movie_id)}")
    if err or not d:
        friendly_error(err or "Unknown error")
        st.stop()

    title = html.escape(d.get("title") or "")
    year = (d.get("release_date") or "")[:4]
    runtime = d.get("runtime")
    rating = d.get("vote_average")
    overview = html.escape(" ".join((d.get("overview") or "No overview available.").split()))
    tagline = html.escape(d.get("tagline") or "")
    chips = "".join(
        f"<span class='chip'>{html.escape(g.get('name',''))}</span>"
        for g in d.get("genres", [])
    )
    meta_parts = []
    if year:
        meta_parts.append(year)
    if runtime:
        meta_parts.append(f"{runtime // 60}h {runtime % 60}m")
    if rating:
        meta_parts.append(f"<b>★ {float(rating):.1f}</b> / 10")
    meta = " &nbsp;•&nbsp; ".join(meta_parts)

    bg = d.get("backdrop_url")
    bg_css = (
        f"background-image:linear-gradient(90deg,rgba(11,13,18,.97) 25%,rgba(11,13,18,.7)),url('{bg}');"
        if bg
        else "background:#141821;"
    )
    poster_html = (
        f'<img class="hero-poster" src="{d["poster_url"]}" alt="{title}">'
        if d.get("poster_url")
        else ""
    )
    tag_html = f'<div class="tagline">“{tagline}”</div>' if tagline else ""

    st.markdown(
        f"""<div class="hero" style="{bg_css}">{poster_html}
<div class="hero-info"><h1>{title}</h1><div class="meta">{meta}</div>
<div class="chips">{chips}</div>{tag_html}<div class="overview">{overview}</div></div></div>""",
        unsafe_allow_html=True,
    )

    section("Recommended for you", "based on story similarity & genre")
    with st.spinner("Finding similar movies…"):
        bundle, err2 = api(
            "/movie/search",
            query=d.get("title") or "",
            tfidf_top_n=12,
            genre_limit=12,
        )

    tab1, tab2 = st.tabs(["✨ Similar stories (AI)", "🎭 More in this genre"])
    with tab1:
        cards = tfidf_to_cards((bundle or {}).get("tfidf_recommendations"))
        if cards:
            grid(cards)
        else:
            st.info("No story-based matches found for this title in our dataset.")
    with tab2:
        gcards = (bundle or {}).get("genre_recommendations") or []
        if not gcards:
            gdata, _ = api("/recommend/genre", tmdb_id=int(movie_id), limit=18)
            gcards = gdata or []
        grid(gcards)

# =====================================================================
# PAGE: HOME
# =====================================================================
else:
    st.markdown(
        """<div class="banner"><h1>Find your next favourite movie</h1>
<p>Search a movie you love — our AI finds films with a similar story, mood and genre.</p></div>""",
        unsafe_allow_html=True,
    )

    label = st.radio(
        "Category",
        list(CATEGORIES.keys()),
        horizontal=True,
        label_visibility="collapsed",
    )
    with st.spinner("Loading movies…  (first load may take a few seconds)"):
        feed, err = api("/home", category=CATEGORIES[label], limit=24)
    if err:
        friendly_error(err)
    else:
        section(label.split(" ", 1)[1])
        grid(feed)

# =====================================================================
# FOOTER
# =====================================================================
st.markdown(
    f"""<div class="foot">{APP_NAME} · Content-based recommendations using TF-IDF &amp; cosine similarity<br>
This product uses the TMDB API but is not endorsed or certified by TMDB.<br>
© 2026 Muhammad Liaqat. All rights reserved.</div>""",
    unsafe_allow_html=True,
)
