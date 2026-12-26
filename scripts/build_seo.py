#!/usr/bin/env python3
"""꿀템공략 검색용 정적 페이지 생성기.

`data/products.json` 하나만 고치고 이 스크립트를 돌리면 아래가 한 번에 갱신됩니다.

  - p/{code}/index.html  : 상품별 검색용 정적 상세 페이지 (JS 없이도 읽히는 본문)
  - sitemap.xml          : 메인(/) + 모든 활성 상품 페이지(p/{code}/)
  - robots.txt           : Allow: / + Sitemap 주소
  - index.html           : <!-- SEO:LIST:START --> ~ <!-- SEO:LIST:END --> 사이의
                           <noscript> 전체 상품 목록 (검색 로봇용 텍스트)

사용법 (저장소 루트에서):
  python3 scripts/build_seo.py          # 생성·갱신
  python3 scripts/build_seo.py --check  # 파일이 최신인지만 확인 (다르면 종료코드 1)

상품 추가·수정 뒤에는 이 스크립트를 돌리고 index.html·p/·sitemap.xml·products.json을
함께 커밋·푸시하면 됩니다. (index.html·app.js·style.css는 직접 고치지 않아도 됩니다.)
"""

from __future__ import annotations

import html
import json
import re
import shutil
import sys
from pathlib import Path

SITE = "https://honeytem.github.io"
GENERATOR = "scripts/build_seo.py"

# app.js의 CAT_LABEL·CAT_EMOJI와 같은 값 (다르면 여기만 고치면 됨)
CATEGORIES = {
    "it": ("디지털·IT", "💡"),
    "living": ("생활·수납", "🧺"),
    "car": ("차량·캠핑", "🚗"),
    "toy": ("완구·퍼즐", "🧩"),
    "fitness": ("운동·홈트", "💪"),
    "kitchen": ("요리·양념", "🍳"),
}

MARK_START = "<!-- SEO:LIST:START"
MARK_END = "<!-- SEO:LIST:END -->"
MARK_RE = re.compile(r"<!-- SEO:LIST:START.*?-->.*?<!-- SEO:LIST:END -->", re.S)
MARK_QUICK_RE = re.compile(r"<!-- SEO:QUICK:START.*?-->.*?<!-- SEO:QUICK:END -->", re.S)
MARK_MAINLD_RE = re.compile(r"<!-- SEO:MAINLD:START.*?-->.*?<!-- SEO:MAINLD:END -->", re.S)

# 채널 계정 (Organization.sameAs·llms.txt·상세 푸터에서 함께 쓴다)
BRAND = {
    "name": "꿀템공략",
    "handle": "@honeytem_target",
    "instagram": "https://www.instagram.com/honeytem_target/",
    "threads": "https://www.threads.com/@honeytem_target",
    "tiktok": "https://www.tiktok.com/@honeytem_target",
}


# ──────────────────────────────────────────────────────────────
# 유틸
# ──────────────────────────────────────────────────────────────
def esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def code_of(p: dict) -> str:
    return str(p.get("code", "")).strip().zfill(3)


def short_title(title: str) -> str:
    """<title>용: 제목 끝의 괄호 부연은 떼고 본 이름만 (예: '(거위목 수전용, +필터 2p)')."""
    stripped = re.sub(r"\s*\([^()]*\)\s*$", "", title or "").strip()
    return stripped or (title or "")


def abs_url(path: str) -> str:
    path = (path or "").strip()
    if re.match(r"^https?://", path, re.I):
        return path
    return SITE + "/" + path.lstrip("/")


def is_http(url) -> bool:
    return isinstance(url, str) and bool(re.match(r"^https?://", url.strip(), re.I))


def cat_label(p: dict) -> str:
    return CATEGORIES.get(p.get("category"), ("기타", "🛍️"))[0]


def cat_emoji(p: dict) -> str:
    return p.get("emoji") or CATEGORIES.get(p.get("category"), ("기타", "🛍️"))[1]


def page_title(p: dict) -> str:
    return f"꿀템공략 {code_of(p)} - {short_title(p.get('title', ''))} | 꿀템공략"


def meta_description(p: dict) -> str:
    code = code_of(p)
    title = (p.get("title") or "").strip()
    summary = (p.get("summary") or "").strip()
    price = (p.get("price") or "").strip()
    text = f"꿀템공략 {code}번 {title}"
    if summary:
        text += f". {summary}"
    if price:
        text += f" 가격대 {price}."
    return text


def price_value(p: dict):
    """products.json의 확인 가격(원). 숫자가 아니거나 없으면 None."""
    v = p.get("priceValue")
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return int(v) if v > 0 else None
    if isinstance(v, str) and v.strip().isdigit():
        n = int(v.strip())
        return n if n > 0 else None
    return None


def faq_items(p: dict) -> list[dict]:
    """상품별 FAQ [{q, a}] — 빈 항목은 버린다."""
    items: list[dict] = []
    for it in p.get("faq") or []:
        if not isinstance(it, dict):
            continue
        q = (it.get("q") or "").strip()
        a = (it.get("a") or "").strip()
        if q and a:
            items.append({"q": q, "a": a})
    return items


def code_ranges(codes: list[str]) -> str:
    """['001','002','004'] -> '001~002, 004'"""
    if not codes:
        return ""
    nums = sorted(int(c) for c in codes)
    parts: list[str] = []
    start = prev = nums[0]
    for n in nums[1:] + [None]:
        if n is not None and n == prev + 1:
            prev = n
            continue
        parts.append(f"{start:03d}" if start == prev else f"{start:03d}~{prev:03d}")
        if n is not None:
            start = prev = n
    return ", ".join(parts)


def load_products(root: Path) -> tuple[dict, list[dict]]:
    data = json.loads((root / "data" / "products.json").read_text(encoding="utf-8"))
    products = [p for p in data.get("products", []) if not p.get("hidden")]
    products.sort(key=code_of)
    return data, products


# ──────────────────────────────────────────────────────────────
# 상품 상세 페이지 (p/{code}/index.html)
# ──────────────────────────────────────────────────────────────
def display_title(p: dict) -> str:
    """첫 화면용 간결 상품명. products.json에 shortTitle이 있으면 그것을, 없으면 제목 끝 괄호만 뗀 값을 쓴다."""
    short = str(p.get("shortTitle") or "").strip()
    return short or short_title(p.get("title") or "")


def checked_when(updated: str) -> str:
    """가격 확인 시점 표기: '2026-12-25' -> '2026.12.25 확인 기준'."""
    text = (updated or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", text)
    if m:
        return f"{m.group(1)}.{m.group(2)}.{m.group(3)} 확인 기준"
    return f"{text} 확인 기준" if text else "등록 시점 확인 기준"


DETAIL_CSS = """
:root{--bg:#0b1424;--surface:#152137;--surface-2:#1a2942;--line:rgba(255,255,255,.075);--line-gold:rgba(247,183,51,.22);--gold:#f7b733;--gold-soft:rgba(247,183,51,.12);--text:#eef3fb;--muted:#93a2b9;--muted-2:#6f7e96;--radius:20px;--shadow:0 12px 30px -14px rgba(0,0,0,.85)}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:radial-gradient(120% 55% at 50% -6%,#1a2c4a 0,rgba(26,44,74,0) 62%),var(--bg);background-attachment:fixed;color:var(--text);font-family:"Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",system-ui,sans-serif;font-size:15px;line-height:1.5;letter-spacing:-.01em;min-height:100vh}
.wrap{width:100%;max-width:520px;margin:0 auto;padding:0 16px 40px}
.screen{min-height:100vh;min-height:100svh;display:flex;flex-direction:column;padding-bottom:10px}
.top{display:flex;padding:12px 2px 10px}
.brand{display:inline-flex;align-items:center;gap:8px;text-decoration:none;color:inherit}
.brand img{width:30px;height:30px;border-radius:50%;object-fit:cover;border:2px solid rgba(247,183,51,.55);background:var(--surface)}
.brand b{display:block;font-size:15px;font-weight:800;letter-spacing:-.03em;line-height:1.15}
.brand small{display:block;font-size:11px;color:var(--muted);font-weight:500;line-height:1.2}
.card{padding:12px 12px 14px;border-radius:22px;border:1px solid var(--line);background:linear-gradient(175deg,var(--surface) 0%,#111c2e 100%);box-shadow:var(--shadow)}
.shot{position:relative;margin:0;aspect-ratio:1/1;border-radius:16px;overflow:hidden;background:#fff;display:grid;place-items:center;border:1px solid rgba(255,255,255,.06)}
.shot img{display:block;width:100%;height:100%;object-fit:cover}
.shot .emoji{font-size:72px;line-height:1}
.badge{position:absolute;top:10px;left:10px;display:inline-flex;align-items:baseline;gap:5px;padding:5px 11px;border-radius:999px;background:rgba(8,14,24,.84);border:1px solid rgba(247,183,51,.5);color:#ffe0a0;font-size:11.5px;font-weight:800;letter-spacing:.02em;line-height:1.2}
.badge b{font-size:15px;font-weight:900;color:#ffd25e;letter-spacing:.03em}
.cat{position:absolute;top:10px;right:10px;padding:5px 10px;border-radius:999px;background:rgba(8,14,24,.84);border:1px solid var(--line);color:#dfe8f6;font-size:11.5px;font-weight:700;line-height:1.2}
h1{margin:13px 2px 0;font-size:19px;line-height:1.34;font-weight:800;letter-spacing:-.025em;color:#f2f6fd;word-break:keep-all;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.price{display:flex;align-items:center;flex-wrap:wrap;gap:5px 8px;margin:9px 2px 0}
.price b{padding:4px 11px;border-radius:999px;border:1px solid var(--line-gold);background:var(--gold-soft);font-size:14px;font-weight:800;color:#ffd98a;line-height:1.35;letter-spacing:-.01em}
.price span{font-size:11.5px;color:var(--muted);font-weight:600}
.cta{display:flex;align-items:center;justify-content:center;gap:6px;min-height:60px;margin-top:14px;padding:0 16px;border-radius:16px;font-size:18px;font-weight:800;letter-spacing:-.02em;line-height:1.25;color:#231a05;text-align:center;text-decoration:none;background:linear-gradient(160deg,#ffd25e,#f0a70c);box-shadow:0 12px 26px -12px rgba(247,183,51,.95);transition:transform .16s ease,filter .16s ease}
.cta:hover{filter:brightness(1.05)}
.cta:active{transform:scale(.985)}
.cta[aria-disabled="true"]{background:#2a3750;color:var(--muted);box-shadow:none}
.disclosure{margin:9px 4px 0;font-size:11.5px;line-height:1.5;color:#a7b4c8;text-align:center;word-break:keep-all}
.hint{margin-top:auto;display:flex;align-items:center;justify-content:center;gap:6px;padding:16px 0 4px;font-size:12.5px;font-weight:700;color:var(--muted);text-decoration:none}
.hint .arrow{display:inline-block;font-size:13px;color:var(--gold)}
.hint:hover{color:#ffe0a0}
.below{padding-top:6px}
.crumb{margin:4px 2px 0;font-size:12px;color:var(--muted-2);font-weight:600}
.crumb a{color:var(--muted);text-decoration:none}
.crumb a:hover{color:var(--gold)}
.sec{margin-top:14px;padding:15px 16px;border-radius:var(--radius);border:1px solid var(--line);background:rgba(255,255,255,.025)}
.sec h2{margin:0 0 9px;font-size:13px;font-weight:800;color:var(--muted);letter-spacing:.01em}
.summary{margin:0;font-size:14px;line-height:1.68;color:#cfd9e8;word-break:keep-all}
.official{margin:12px 0 0;padding-top:11px;border-top:1px solid var(--line);font-size:12px;line-height:1.55;color:var(--muted-2);word-break:keep-all}
.meta-note{margin:10px 0 0;font-size:12px;line-height:1.55;color:var(--muted-2);word-break:keep-all}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:0;padding:0;list-style:none}
.chips li{padding:5px 10px;border-radius:999px;border:1px solid var(--line);background:rgba(255,255,255,.035);font-size:12px;color:#b9c6d9;font-weight:600}
.faq-list{margin:0;display:flex;flex-direction:column;gap:11px}
.faq-item{margin:0}
.faq-item dt{font-size:13.5px;font-weight:800;line-height:1.45;color:#eaf1fc;word-break:keep-all}
.faq-item dt::before{content:"Q. ";color:var(--gold)}
.faq-item dd{margin:4px 0 0;font-size:13px;line-height:1.62;color:#b9c6d9;word-break:keep-all}
.faq-item dd::before{content:"A. ";color:var(--muted);font-weight:700}
.pager{display:flex;flex-direction:column;gap:8px;margin-top:14px}
.pager a{display:block;padding:12px 14px;border-radius:14px;border:1px solid var(--line);background:var(--surface);color:#e8eefa;text-decoration:none;font-size:13px;font-weight:700;word-break:keep-all}
.pager a:hover{border-color:var(--line-gold)}
.pager small{display:block;margin-bottom:2px;font-size:11px;color:var(--muted-2);font-weight:600}
footer{margin-top:20px;text-align:center;font-size:11px;line-height:1.6;color:var(--muted-2);word-break:keep-all}
footer p{margin:0}
footer a{color:var(--muted);text-decoration:none}
footer .home-link{display:inline-block;margin-bottom:10px;font-size:13px;font-weight:800;color:#ffd98a}
footer .btn-ghost{display:flex;align-items:center;justify-content:center;min-height:46px;margin:0 0 12px;padding:0 14px;border-radius:14px;border:1px solid var(--line-gold);background:rgba(247,183,51,.07);color:#ffe0a0;font-size:13px;font-weight:800;text-decoration:none}
footer .btn-ghost:hover{background:rgba(247,183,51,.14)}
@media (min-width:600px){.wrap{padding:0 20px 48px}}
@media (prefers-reduced-motion:reduce){*{transition-duration:.001ms !important}html{scroll-behavior:auto}}
""".strip()


def render_detail(p: dict, prev_p: dict | None, next_p: dict | None, updated: str = "") -> str:
    code = code_of(p)
    title = (p.get("title") or "").strip()
    name = display_title(p)
    summary = (p.get("summary") or "").strip()
    price = (p.get("price") or "").strip()
    tags = [t for t in (p.get("tags") or []) if t]
    url = (p.get("url") or "").strip()
    canonical = f"{SITE}/p/{code}/"
    og_image = abs_url(p["image"]) if p.get("image") else f"{SITE}/assets/img/og.png"
    ptitle = page_title(p)
    pdesc = meta_description(p)
    keywords = ", ".join([f"꿀템공략 {code}", title] + tags)

    # 첫 화면: 번호 배지 + 상품 이미지 + 간결한 상품명(2줄) + 가격(확인 시점)
    if p.get("image"):
        thumb = (
            f'<img src="{esc(abs_url(p["image"]))}" alt="{esc(f"꿀템공략 {code} {title}")}" '
            f'width="600" height="600" fetchpriority="high" decoding="async">'
        )
    else:
        thumb = f'<span class="emoji" aria-hidden="true">{esc(cat_emoji(p))}</span>'

    # 첫 화면: 큰 메인 CTA 1개 (기본 링크, ?ref= 채널값은 아래 스크립트가 채널별 링크로 바꾼다)
    if is_http(url):
        cta = (
            f'<a class="cta" id="coupang" href="{esc(url)}" target="_blank" '
            f'rel="sponsored noopener noreferrer">쿠팡에서 상품·최신가 보기 →</a>'
        )
    else:
        cta = '<span class="cta" aria-disabled="true">쿠팡 링크 준비 중</span>'

    pv = price_value(p)
    price_label = price or (f"{pv:,}원" if pv else "가격 확인")
    price_kind = "가격대" if "원대" in price_label else "확인가"
    price_html = (
        f'<p class="price"><b>{price_kind} {esc(price_label)}</b>'
        f'<span>{esc(checked_when(updated))}</span></p>'
    )

    # 첫 화면 아래: 상품 설명(요약·공식 상품명·가격 안내) + FAQ + 키워드 + 이전·다음 + 전체 목록
    official_html = ""
    if name != title and title:
        official_html = f'<p class="official">쿠팡 등록 상품명: {esc(title)}</p>'
    summary_html = (
        '<section class="sec" aria-label="상품 설명">'
        "<h2>상품 설명</h2>"
        f'<p class="summary">{esc(summary)}</p>'
        f"{official_html}"
        '<p class="meta-note">가격·재고·배송은 쿠팡에서 확인해 주세요. 표시 가격은 확인 시점 기준이라 변동될 수 있습니다.</p>'
        "</section>"
    )

    if tags:
        chips = "".join(f"<li>#{esc(t)}</li>" for t in tags)
        tags_html = (
            '<section class="sec" aria-label="관련 키워드">'
            "<h2>관련 키워드</h2>"
            f'<ul class="chips">{chips}</ul>'
            "</section>"
        )
    else:
        tags_html = ""

    pager_links = []
    if prev_p:
        pager_links.append(
            f'<a href="{SITE}/p/{code_of(prev_p)}/"><small>← 이전 상품 {code_of(prev_p)}번</small>'
            f"{esc(prev_p.get('title') or '')}</a>"
        )
    if next_p:
        pager_links.append(
            f'<a href="{SITE}/p/{code_of(next_p)}/"><small>다음 상품 {code_of(next_p)}번 →</small>'
            f"{esc(next_p.get('title') or '')}</a>"
        )
    pager_html = f'<nav class="pager" aria-label="이전·다음 상품">{"".join(pager_links)}</nav>' if pager_links else ""

    brand = BRAND

    # 상품별 FAQ (본문에 보이는 Q&A와 FAQPage 구조화 데이터가 같은 내용)
    faq = faq_items(p)
    if faq:
        faq_rows = "".join(
            f'<div class="faq-item"><dt>{esc(it["q"])}</dt><dd>{esc(it["a"])}</dd></div>'
            for it in faq
        )
        faq_html = (
            '<section class="sec" aria-label="자주 묻는 질문">'
            "<h2>자주 묻는 질문</h2>"
            f'<dl class="faq-list">{faq_rows}</dl>'
            "</section>"
        )
    else:
        faq_html = ""

    # 구조화 데이터: BreadcrumbList + Product(+Offer) + FAQPage
    ld_blocks: list[dict] = [
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "꿀템공략", "item": f"{SITE}/"},
                {"@type": "ListItem", "position": 2, "name": f"꿀템공략 {code}", "item": canonical},
            ],
        }
    ]
    product_ld: dict = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": title,
        "sku": code,
        "category": cat_label(p),
        "description": summary,
        "url": canonical,
    }
    if p.get("image"):
        product_ld["image"] = abs_url(p["image"])
    if is_http(url) and pv:
        product_ld["offers"] = {
            "@type": "Offer",
            "url": url,
            "price": pv,
            "priceCurrency": "KRW",
        }
    ld_blocks.append(product_ld)
    if faq:
        ld_blocks.append(
            {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": it["q"],
                        "acceptedAnswer": {"@type": "Answer", "text": it["a"]},
                    }
                    for it in faq
                ],
            }
        )
    ld_json = "\n".join(
        '<script type="application/ld+json">\n'
        + json.dumps(block, ensure_ascii=False, indent=2).replace("</", "<\\/")
        + "\n</script>"
        for block in ld_blocks
    )

    # 채널별 쿠팡 링크 분기용 (app.js의 channelFromUrl과 같은 규칙)
    channels = {k: v for k, v in (p.get("channels") or {}).items() if is_http(v)}
    ch_json = json.dumps(channels, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="generator" content="{GENERATOR}">
<title>{esc(ptitle)}</title>
<meta name="description" content="{esc(pdesc)}">
<meta name="keywords" content="{esc(keywords)}">
<meta name="robots" content="index,follow">
<meta name="theme-color" content="#0b1424">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="product">
<meta property="og:site_name" content="꿀템공략">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{esc(ptitle)}">
<meta property="og:description" content="{esc(pdesc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(og_image)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(ptitle)}">
<meta name="twitter:description" content="{esc(pdesc)}">
<meta name="twitter:image" content="{esc(og_image)}">
<link rel="icon" href="{SITE}/assets/img/favicon.png" type="image/png">
<link rel="apple-touch-icon" href="{SITE}/assets/img/apple-touch-icon.png">
<style>
{DETAIL_CSS}
</style>

<!-- 유입·클릭 추적 (GoatCounter) — 메인 페이지와 같은 방식, 쿠키 없음 -->
<script>
  (function () {{
    var p = new URLSearchParams(location.search);
    var src = (p.get('ref') || p.get('src') || p.get('source') || p.get('utm_source') || '').trim().toLowerCase();
    window.goatcounter = window.goatcounter || {{}};
    window.goatcounter.path = function () {{ return location.pathname || '/'; }};
    if (src) window.goatcounter.referrer = function () {{ return src; }};
  }})();
</script>
<script data-goatcounter="https://honeytem.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
{ld_json}
</head>
<body>
<main class="wrap">

  <div class="screen">
    <header class="top">
      <a class="brand" href="{SITE}/" aria-label="꿀템공략 홈">
        <img src="{SITE}/assets/img/profile.png" width="30" height="30" alt="꿀템공략 프로필 이미지">
        <span><b>꿀템공략</b><small>@honeytem_target</small></span>
      </a>
    </header>

    <article class="card" aria-label="꿀템공략 {esc(code)} 상품">
      <figure class="shot">
        {thumb}
        <span class="badge">꿀템공략 <b>{esc(code)}</b></span>
        <span class="cat">{esc(cat_label(p))}</span>
      </figure>
      <h1>{esc(name)}</h1>
      {price_html}
      {cta}
      <p class="disclosure">이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>
    </article>

    <a class="hint" href="#detail"><span>상품 설명 · 자주 묻는 질문 보기</span><span class="arrow" aria-hidden="true">↓</span></a>
  </div>

  <div class="below" id="detail">
    <nav class="crumb" aria-label="현재 위치"><a href="{SITE}/">홈</a> › <span>꿀템공략 {esc(code)}</span></nav>

    {summary_html}

    {faq_html}

    {tags_html}

    {pager_html}

    <footer>
      <a class="home-link" href="{SITE}/">꿀템공략 전체 상품 보기 →</a>
      <a class="btn-ghost" id="home-search" href="{SITE}/?q={esc(code)}">꿀템공략 메인에서 {esc(code)}번 검색 →</a>
      <p>채널: <a href="{brand['instagram']}" rel="noopener noreferrer">인스타그램 @honeytem_target</a> · <a href="{brand['threads']}" rel="noopener noreferrer">스레드 @honeytem_target</a> · <a href="{brand['tiktok']}" rel="noopener noreferrer">틱톡 @honeytem_target</a></p>
      <p>이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>
    </footer>
  </div>

</main>
<script>
(function () {{
  'use strict';
  var code = {json.dumps(code)};
  var title = {json.dumps(title, ensure_ascii=False).replace("</", "<\\/")};
  var channels = {ch_json};
  var alias = {{ instagram: 'instagram', insta: 'instagram', ig: 'instagram', threads: 'threads', thread: 'threads', th: 'threads', tiktok: 'tiktok', 'tik-tok': 'tiktok', tt: 'tiktok' }};
  var params = new URLSearchParams(location.search);
  var src = (params.get('utm_source') || params.get('ref') || params.get('src') || params.get('source') || '').trim().toLowerCase();
  var ch = alias[src] || '';

  // SNS 링크의 유입 꼬리표(?utm_source= 등)가 있으면 그 채널의 쿠팡 링크로 보낸다 (메인 페이지 app.js와 같은 규칙)
  var coupang = document.getElementById('coupang');
  if (coupang) {{
    if (ch && typeof channels[ch] === 'string' && /^https?:\\/\\//i.test(channels[ch])) coupang.setAttribute('href', channels[ch]);
    coupang.addEventListener('click', function () {{
      var g = window.goatcounter;
      if (g && typeof g.count === 'function') {{
        try {{ g.count({{ path: 'click-' + code, title: '상품클릭 ' + code + (ch ? ' [' + ch + ']' : '') + ' ' + title, event: true }}); }} catch (e) {{}}
      }}
    }});
  }}

  // 메인으로 돌아갈 때도 유입 꼬리표를 유지한다
  var home = document.getElementById('home-search');
  if (home) {{
    var keys = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term', 'ref', 'src', 'source'];
    var extra = [];
    keys.forEach(function (k) {{ var v = params.get(k); if (v) extra.push(k + '=' + encodeURIComponent(v)); }});
    if (extra.length) home.setAttribute('href', home.getAttribute('href') + '&' + extra.join('&'));
  }}
}})();
</script>
</body>
</html>
"""


# ──────────────────────────────────────────────────────────────
# 메인 페이지 <noscript> 전체 상품 목록
# ──────────────────────────────────────────────────────────────
def render_noscript(products: list[dict]) -> str:
    codes = [code_of(p) for p in products]
    scope = code_ranges(codes)
    sample = codes[-1] if codes else "017"
    lines = [
        "  <noscript>",
        '    <section class="nojs-seo" aria-label="꿀템공략 전체 상품 목록">',
        f"      <h2>꿀템공략 전체 상품 목록 ({len(products)}개 · {esc(scope)}번)</h2>",
        "      <p>인스타그램·스레드·틱톡 <b>@honeytem_target</b> 꿀템공략에서 소개하는 1~5만 원대 가성비 IT·생활꿀템입니다. "
        f"상품 번호(예: 꿀템공략 {esc(sample)})를 누르면 상세 안내 페이지로 이동합니다.</p>",
        '      <ul class="nojs-list">',
    ]
    for p in products:
        code = code_of(p)
        title = (p.get("title") or "").strip()
        summary = (p.get("summary") or "").strip()
        price = (p.get("price") or "").strip()
        meta = f' <span class="nojs-meta">{esc(cat_label(p))}' + (f" · {esc(price)}" if price else "") + "</span>"
        line = (
            f'        <li><a href="{SITE}/p/{code}/">꿀템공략 {code} · {esc(title)}</a>{meta}'
            + (f"<br>{esc(summary)}" if summary else "")
            + "</li>"
        )
        lines.append(line)
    lines += [
        "      </ul>",
        '      <p>채널: <a href="https://www.instagram.com/honeytem_target/">인스타그램 @honeytem_target</a> · '
        '<a href="https://www.threads.com/@honeytem_target">스레드 @honeytem_target</a> · '
        '<a href="https://www.tiktok.com/@honeytem_target">틱톡 @honeytem_target</a></p>',
        "    </section>",
        "  </noscript>",
    ]
    return "\n".join(lines)


def replace_noscript(index_html: str, block: str) -> str:
    if not MARK_RE.search(index_html):
        raise SystemExit(
            "index.html에서 <!-- SEO:LIST:START --> ~ <!-- SEO:LIST:END --> 마커를 찾지 못했습니다."
        )
    replacement = (
        "<!-- SEO:LIST:START (scripts/build_seo.py 자동 생성 — 손으로 고치지 말 것) -->\n"
        f"{block}\n"
        "  <!-- SEO:LIST:END -->"
    )
    return MARK_RE.sub(lambda _m: replacement, index_html, count=1)


def replace_quick(index_html: str, block: str) -> str:
    if not MARK_QUICK_RE.search(index_html):
        raise SystemExit(
            "index.html에서 <!-- SEO:QUICK:START --> ~ <!-- SEO:QUICK:END --> 마커를 찾지 못했습니다."
        )
    replacement = (
        "<!-- SEO:QUICK:START (scripts/build_seo.py 자동 생성 — 손으로 고치지 말 것) -->\n"
        f"{block}\n"
        "  <!-- SEO:QUICK:END -->"
    )
    return MARK_QUICK_RE.sub(lambda _m: replacement, index_html, count=1)


def replace_mainld(index_html: str, block: str) -> str:
    if not MARK_MAINLD_RE.search(index_html):
        raise SystemExit(
            "index.html에서 <!-- SEO:MAINLD:START --> ~ <!-- SEO:MAINLD:END --> 마커를 찾지 못했습니다."
        )
    replacement = (
        "<!-- SEO:MAINLD:START (scripts/build_seo.py 자동 생성 — 손으로 고치지 말 것) -->\n"
        f"{block}\n"
        "<!-- SEO:MAINLD:END -->"
    )
    return MARK_MAINLD_RE.sub(lambda _m: replacement, index_html, count=1)


# ──────────────────────────────────────────────────────────────
# 메인 첫 화면 추천 카드 (최신 상품 1개 + 인기 상품 2개, 완절 클릭 = 쿠팡)
# ──────────────────────────────────────────────────────────────
def render_quickpicks(products: list[dict], popular: list[str]) -> str:
    """최신 상품(코드가 가장 큰 상품)과 인기 상품을 카드 전체가 쿠팡 링크로 가는 앵커로 만든다.
    채널별 링크(?ref= 등) 분기는 app.js가 같은 data-code로 바꿔 준다."""
    if not products:
        return '<section class="quickpicks" id="quickpicks" hidden></section>'
    by_code = {code_of(p): p for p in products}
    main_p = products[-1]
    side: list[dict] = []
    for c in popular or []:
        cc = str(c).strip().zfill(3)
        if cc != code_of(main_p) and cc in by_code and by_code[cc] not in side:
            side.append(by_code[cc])
        if len(side) == 2:
            break
    for p in reversed(products[:-1]):
        if len(side) >= 2:
            break
        if p not in side:
            side.append(p)

    def card(p: dict, mini: bool) -> str:
        code = code_of(p)
        url = (p.get("url") or "").strip()
        name = short_title(p.get("title") or "")
        price = (p.get("price") or "").strip()
        cat = cat_label(p)
        # 미니 카드는 좁아서 짧은 쪽(가격)만, 메인 카드는 카테고리+가격을 보여 준다
        meta = ((price or cat) if mini else (cat + (f" · {price}" if price else ""))).strip()
        has_url = is_http(url)
        href = url if has_url else f"{SITE}/p/{code}/"
        ext = ' target="_blank" rel="sponsored noopener noreferrer"' if has_url else ""
        if p.get("image"):
            img = (
                f'<img src="{esc(p["image"])}" alt="{esc(f"꿀템공략 {code} {name}")}" '
                f'loading="{"lazy" if mini else "eager"}" decoding="async">'
            )
        else:
            img = f'<span class="qp-emoji" aria-hidden="true">{esc(cat_emoji(p))}</span>'
        badge = (
            '<span class="qp-badge qp-badge-hot">🔥 인기</span>'
            if mini
            else '<span class="qp-badge">✨ 최신 상품</span>'
        )
        cls = "qp qp-mini" if mini else "qp qp-main"
        go_text = "쿠팡 →" if mini else "쿠팡에서 보기 →"
        return (
            f'    <a class="{cls}" href="{esc(href)}"{ext} data-code="{esc(code)}" '
            f'aria-label="꿀템공략 {esc(code)} {esc(name)} — 쿠팡에서 보기">'
            f'<span class="qp-thumb">{img}<span class="qp-code">{esc(code)}</span></span>'
            '<span class="qp-body">'
            f'{badge}'
            f'<span class="qp-name">{esc(name)}</span>'
            f'<span class="qp-meta">{esc(meta)}</span>'
            f'<span class="qp-go">{go_text}</span>'
            '</span>'
            '</a>'
        )

    side_html = "\n".join(card(p, mini=True) for p in side)
    return (
        '<section class="quickpicks" id="quickpicks" aria-label="추천 상품 바로가기">\n'
        '    <div class="qp-head"><h2>바로 쿠팡에서 보기</h2><span class="qp-sub">번호 검색 없이 한 번에</span></div>\n'
        f'{card(main_p, mini=False)}\n'
        '    <div class="qp-row">\n'
        f'{side_html}\n'
        '    </div>\n'
        '  </section>'
    )


# ──────────────────────────────────────────────────────────────
# 메인 페이지 JSON-LD (WebSite · Organization · ItemList)
# ──────────────────────────────────────────────────────────────
def render_main_ld(data: dict, products: list[dict]) -> str:
    codes = [code_of(p) for p in products]
    ranges = code_ranges(codes)
    bio = ((data.get("brand") or {}).get("bio") or "1~5만 원대 가성비 IT·생활꿀템 큐레이션").strip()
    items = [
        {
            "@type": "ListItem",
            "position": i,
            "url": f"{SITE}/p/{code_of(p)}/",
            "name": f"꿀템공략 {code_of(p)} · {(p.get('title') or '').strip()}",
        }
        for i, p in enumerate(products, 1)
    ]
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": f"{SITE}/#website",
                "url": f"{SITE}/",
                "name": BRAND["name"],
                "description": bio,
                "inLanguage": "ko-KR",
                "publisher": {"@id": f"{SITE}/#organization"},
            },
            {
                "@type": "Organization",
                "@id": f"{SITE}/#organization",
                "name": BRAND["name"],
                "url": f"{SITE}/",
                "logo": {"@type": "ImageObject", "url": f"{SITE}/assets/img/profile.png"},
                "sameAs": [BRAND["instagram"], BRAND["threads"], BRAND["tiktok"]],
            },
            {
                "@type": "ItemList",
                "@id": f"{SITE}/#itemlist",
                "name": f"꿀템공략 상품 목록 ({ranges})",
                "numberOfItems": len(items),
                "itemListElement": items,
            },
        ],
    }
    return (
        '<script type="application/ld+json">\n'
        + json.dumps(graph, ensure_ascii=False, indent=2).replace("</", "<\\/")
        + "\n</script>"
    )


# ──────────────────────────────────────────────────────────────
# llms.txt (AI 챗봇·검색용 사이트 요약, https://llmstxt.org)
# ──────────────────────────────────────────────────────────────
def render_llms(data: dict, products: list[dict]) -> str:
    codes = [code_of(p) for p in products]
    ranges = code_ranges(codes)
    bio = ((data.get("brand") or {}).get("bio") or "1~5만 원대 가성비 IT·생활꿀템 큐레이션").strip()
    latest = products[-1] if products else None
    lines: list[str] = [
        "# 꿀템공략",
        "",
        f"> 꿀템공략({BRAND['handle']})은 인스타그램·스레드·틱톡에서 소개하는 {bio}입니다. "
        "영상에서 본 제품번호(예: 꿀템공략 018)로 상품을 찾아 쿠팡 링크로 바로 연결합니다.",
        "",
        "## 사이트 정보",
        "",
        f"- 사이트: {SITE}/",
        f"- 채널: 인스타그램 {BRAND['instagram']} · 스레드 {BRAND['threads']} · 틱톡 {BRAND['tiktok']}",
        f"- 상품: {len(products)}개 (등록 번호 {ranges})",
    ]
    if latest:
        lines.append(
            f"- 최신 상품: {code_of(latest)} · {short_title(latest.get('title') or '')} — {SITE}/p/{code_of(latest)}/"
        )
    lines += [
        "- 상품 상세 페이지: https://honeytem.github.io/p/{번호}/",
        "- 번호로 바로 열기: https://honeytem.github.io/?q={번호}",
        "- 가격·재고·배송은 쿠팡 상품 페이지 기준이며 변동될 수 있습니다.",
        "- 이 사이트는 쿠팡 파트너스 활동의 일환으로 일정액의 수수료를 제공받습니다.",
        "",
        "## 상품 목록",
        "",
    ]
    for p in products:
        code = code_of(p)
        title = (p.get("title") or "").strip()
        summary = (p.get("summary") or "").strip()
        price = (p.get("price") or "").strip()
        pv = price_value(p)
        lines.append(f"### {code} · {title}")
        lines.append(f"- 카테고리: {cat_label(p)}")
        price_line = price
        if pv:
            price_line = f"{price} (등록 시점 확인가 {pv:,}원)" if price else f"등록 시점 확인가 {pv:,}원"
        if price_line:
            lines.append(f"- 가격대: {price_line}")
        if summary:
            lines.append(f"- 요약: {summary}")
        lines.append(f"- 상세 페이지: {SITE}/p/{code}/")
        url = (p.get("url") or "").strip()
        if is_http(url):
            lines.append(f"- 쿠팡 링크: {url}")
        lines.append("")
    lines += [
        "## 참고",
        "",
        "- 각 상품 상세 페이지에는 Product·FAQPage 구조화 데이터와 자주 묻는 질문이 있습니다.",
        "- 상품에 없는 스펙이나 후기는 지어내지 않습니다. 표기된 정보는 data/products.json의 확인 내용 기준입니다.",
        "",
    ]
    return "\n".join(lines)


# ──────────────────────────────────────────────────────────────
# sitemap.xml / robots.txt
# ──────────────────────────────────────────────────────────────
def render_sitemap(products: list[dict], updated: str) -> str:
    lastmod = f"\n    <lastmod>{esc(updated)}</lastmod>" if updated else ""
    rows = [
        "  <url>",
        f"    <loc>{SITE}/</loc>{lastmod}",
        "    <changefreq>daily</changefreq>",
        "    <priority>1.0</priority>",
        "  </url>",
    ]
    for p in products:
        code = code_of(p)
        rows += [
            "  <url>",
            f"    <loc>{SITE}/p/{code}/</loc>{lastmod}",
            "    <changefreq>weekly</changefreq>",
            "    <priority>0.8</priority>",
            "  </url>",
        ]
    body = "\n".join(rows)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{body}\n"
        "</urlset>\n"
    )


def render_robots() -> str:
    return (
        "User-agent: *\n"
        "Allow: /\n"
        "\n"
        f"Sitemap: {SITE}/sitemap.xml\n"
    )


# ──────────────────────────────────────────────────────────────
# 빌드
# ──────────────────────────────────────────────────────────────
def build_outputs(root: Path) -> tuple[dict[str, str], list[dict]]:
    data, products = load_products(root)
    updated = str(data.get("updated") or "").strip()
    popular = [str(c) for c in (data.get("popular") or [])]

    outputs: dict[str, str] = {}
    for i, p in enumerate(products):
        prev_p = products[i - 1] if i > 0 else None
        next_p = products[i + 1] if i + 1 < len(products) else None
        outputs[f"p/{code_of(p)}/index.html"] = render_detail(p, prev_p, next_p, updated)

    outputs["sitemap.xml"] = render_sitemap(products, updated)
    outputs["robots.txt"] = render_robots()
    outputs["llms.txt"] = render_llms(data, products)

    idx_path = root / "index.html"
    index_html = idx_path.read_text(encoding="utf-8")
    index_html = replace_quick(index_html, render_quickpicks(products, popular))
    index_html = replace_mainld(index_html, render_main_ld(data, products))
    outputs["index.html"] = replace_noscript(index_html, render_noscript(products))
    return outputs, products


def stale_page_dirs(root: Path, active_codes: set[str]) -> list[Path]:
    """활성 상품에서 빠진(=hidden·삭제된) 예전 생성 페이지 폴더. 우리가 만든 페이지만 지운다."""
    pdir = root / "p"
    stale: list[Path] = []
    if not pdir.is_dir():
        return stale
    for d in sorted(pdir.iterdir()):
        if not d.is_dir() or d.name in active_codes:
            continue
        idx = d / "index.html"
        if idx.is_file():
            text = idx.read_text(encoding="utf-8", errors="ignore")
            if f'name="generator" content="{GENERATOR}"' in text:
                stale.append(d)
    return stale


def main(argv: list[str]) -> int:
    check = "--check" in argv
    root = Path(__file__).resolve().parent.parent
    outputs, products = build_outputs(root)
    active_codes = {code_of(p) for p in products}
    stale = stale_page_dirs(root, active_codes)

    if check:
        changed = []
        for rel, text in outputs.items():
            fp = root / rel
            if not fp.is_file() or fp.read_text(encoding="utf-8") != text:
                changed.append(rel)
        changed += [str(d.relative_to(root)) for d in stale]
        if changed:
            print("갱신이 필요한 파일:\n" + "\n".join(" - " + c for c in changed))
            return 1
        print(f"최신 상태입니다. (상품 페이지 {len(products)}개)")
        return 0

    for rel, text in outputs.items():
        fp = root / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(text, encoding="utf-8", newline="\n")
    for d in stale:
        shutil.rmtree(d)

    print(
        f"완료: 상품 페이지 {len(products)}개 (p/001 ~ p/{code_of(products[-1])}) · "
        "sitemap.xml · robots.txt · llms.txt · index.html 추천 카드·JSON-LD·noscript 목록"
    )
    if stale:
        print("정리한 예전 페이지: " + ", ".join(str(d.relative_to(root)) for d in stale))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
