# logic/models.py
import re
import html
from typing import Any, Dict, Union

class PaperRecord:
    """
    Minimal container for a paper record.
    Expected input dict keys: index, authors, title, venue, abbrev, location, date, doi, ranking
    ranking can be dict or string ("GGS: A; CORE: A; ...") or empty.
    """
    def __init__(self, data: Dict[str, Any]):
        self.index = (data.get('index') or '').strip()
        self.authors = (data.get('authors') or '').strip()
        self.title = (data.get('title') or '').strip()
        self.venue = (data.get('venue') or '').strip()
        self.abbrev = (data.get('abbrev') or '').strip()
        self.location = (data.get('location') or '').strip()
        self.date = (data.get('date') or '').strip()
        self.doi = (data.get('doi') or '').strip()
        self.ranking_raw = data.get('ranking') or {}  # keep raw for flexibility

        # Normalize ranking into either dict or string:
        if isinstance(self.ranking_raw, dict):
            self.ranking = {str(k).strip(): str(v).strip() for k, v in self.ranking_raw.items() if str(v).strip()}
        elif isinstance(self.ranking_raw, str):
            r = self.ranking_raw.strip()
            # try parse "K: V; K2: V2" into dict
            if ':' in r:
                d = {}
                for part in re.split(r';\s*', r):
                    if ':' in part:
                        k, v = map(str.strip, part.split(':', 1))
                        if k and v:
                            d[k] = v
                if d:
                    self.ranking = d
                else:
                    self.ranking = r  # keep raw string if parsing failed
            else:
                self.ranking = r if r else {}
        else:
            self.ranking = {}

    def __repr__(self):
        return f"<PaperRecord {self.index} {self.title[:30]!r}>"


def _escape(text: str) -> str:
    """Escape text for HTML but preserve existing minimal formatting (none here)."""
    return html.escape(text or '')


def _format_ranking(ranking: Union[Dict[str, str], str]) -> str:
    """
    Produce the ranking string formatted like your examples:
    - If contains acceptance rate -> show (Acceptance rate: 39%)
    - Else join key: value with '; ' and wrap in parentheses
    Returns empty string if no ranking.
    """
    if not ranking:
        return ''

    # If it's a string that's not key:value formatted, use it as-is (escaped)
    if isinstance(ranking, str):
        r = ranking.strip()
        if not r:
            return ''
        return f"(<b>{_escape(r)}</b>)"

    # ranking is a dict
    # Normalize keys (to detect acceptance rate)
    lower_keys = {k.lower(): k for k in ranking.keys()}

    # detect acceptance rate key (case-insensitive contains 'accept')
    acc_key = None
    for lk, orig_k in lower_keys.items():
        if 'accept' in lk:
            acc_key = orig_k
            break

    if acc_key:
        val = ranking.get(acc_key, '').strip()
        if not val:
            return ''
        # show exactly: (Acceptance rate: 39%)
        return f"(Acceptance rate: {_escape(val)})"

    # otherwise join all as "GGS: 2/A; CORE: A; LiveSHINE: A+"
    parts = []
    for k, v in ranking.items():
        kk = _escape(str(k))
        vv = _escape(str(v))
        parts.append(f"{kk}: {vv}")
    if parts:
        return f"({'; '.join(parts)})"
    return ''


def build_html_from_record(rec: PaperRecord) -> str:
    """
    Build HTML snippet in the exact style you requested.
    Example output:

    [C354] Author1, Author2.
    <br> Title.
    <br>In <i> Proceedings of ... <br><b>(ABBREV)</b></i>, in press, Location, Date.
    <br><b><font color="#339900">(GGS: 2/A; CORE: A)</font></b>
    <br><br>
    """
    esc = _escape

    lines = []

    # 1) Index + authors line: include index if present (should already have [] if present)
    first_part = f"{esc(rec.index)} " if rec.index else ""
    authors_part = esc(rec.authors) if rec.authors else ""
    if first_part or authors_part:
        # ensure trailing dot
        line0 = f"{first_part}{authors_part}".strip()
        if line0 and not line0.endswith('.'):
            line0 = line0 + '.'
        lines.append(line0)

    # 2) Title line (preceded by <br>)
    if rec.title:
        title = esc(rec.title)
        if not title.endswith('.'):
            title = title + '.'
        lines.append("<br> " + title)

    # 3) Venue block: "In <i> Proceedings of ... <br><b>(ABBREV)</b></i>, in press, Location, Date."
    venue_parts = []
    if rec.venue:
        venue_parts.append(esc(rec.venue))
    # We'll place abbrev in parentheses inside bold within italic if present
    venue_html = ""
    if venue_parts:
        venue_html = "In <i> " + venue_parts[0]
        if rec.abbrev:
            venue_html += "<br><b>(" + esc(rec.abbrev) + ")</b>"
        venue_html += "</i>"
    # rest: in press, location, date
    trailing = []
    # always include "in press" as in examples when venue exists
    if venue_html:
        trailing.append("in press")
    if rec.location:
        trailing.append(esc(rec.location))
    if rec.date:
        trailing.append(esc(rec.date))
    if venue_html:
        if trailing:
            venue_html = venue_html + ", " + ", ".join(trailing) + "."
        else:
            venue_html = venue_html + "."
        lines.append("<br>" + venue_html)

    # 4) DOI (if present) — keep on its own line (not in your examples often, but included safely)
    if rec.doi:
        doi = esc(rec.doi)
        # If looks like URL, make clickable
        if doi.startswith("http://") or doi.startswith("https://"):
            lines.append("<br> DOI: <a href='" + doi + "' target='_blank'>" + doi + "</a>.")
        else:
            lines.append("<br> DOI: " + doi + ".")

    # 5) Ranking: formatted and colored
    ranking_str = _format_ranking(rec.ranking)
    if ranking_str:
        # Wrap exactly like your examples: <br><b><font color="#339900">( ... )</font></b>
        # ranking_str already contains parentheses if present; ensure we don't double parentheses
        inner = ranking_str
        # if inner starts with "(" and ends with ")", strip them because we add them below to match examples style
        if inner.startswith('(') and inner.endswith(')'):
            inner_content = inner[1:-1]
        else:
            inner_content = inner
        # escape inner_content (already escaped) and assemble
        lines.append("<br><b><font color=\"#339900\">(" + inner_content + ")</font></b>")

    # 6) final breaks
    lines.append("<br><br>")

    # join with newline to keep HTML readable
    html_snippet = "\n".join(lines)
    return html_snippet
