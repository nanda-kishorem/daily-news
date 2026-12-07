import feedparser, smtplib, os, html, re
from datetime import datetime, timedelta, timezone
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

feedparser.USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"

IST = timezone(timedelta(hours=5, minutes=30))
now = datetime.now(IST)
today = now.strftime("%A, %d %B %Y")
cutoff = datetime.now(timezone.utc) - timedelta(hours=36)

H = "https://www.thehindu.com"
IE = "https://indianexpress.com"
TOI = "https://timesofindia.indiatimes.com/rssfeeds"

# (emoji, title, colour, [(source name, feed url), ...], number of stories)
SECTIONS = [
    ("🔥", "Top Headlines", "#c0392b", [
        ("The Hindu", f"{H}/news/national/feeder/default.rss"),
        ("NDTV", "https://feeds.feedburner.com/ndtvnews-top-stories"),
        ("Indian Express", f"{IE}/section/india/feed/"),
    ], 6),
    ("🌴", "Tamil Nadu", "#d35400", [
        ("The Hindu", f"{H}/news/national/tamil-nadu/feeder/default.rss"),
        ("Times of India", f"{TOI}/2950623.cms"),
    ], 7),
    ("🏙️", "Chennai", "#16a085", [
        ("The Hindu", f"{H}/news/cities/chennai/feeder/default.rss"),
    ], 4),
    ("🏛️", "Politics", "#8e44ad", [
        ("Indian Express", f"{IE}/section/political-pulse/feed/"),
        ("NDTV", "https://feeds.feedburner.com/ndtvnews-india-news"),
        ("The Hindu", f"{H}/news/national/feeder/default.rss"),
    ], 5),
    ("📈", "Markets & Economy", "#27ae60", [
        ("The Hindu", f"{H}/business/Economy/feeder/default.rss"),
        ("The Hindu", f"{H}/business/markets/feeder/default.rss"),
        ("Indian Express", f"{IE}/section/business/feed/"),
    ], 6),
    ("📰", "Current Affairs", "#2c3e50", [
        ("The Hindu", f"{H}/news/international/feeder/default.rss"),
        ("Indian Express", f"{IE}/section/explained/feed/"),
    ], 5),
    ("🚀", "Tech & Science", "#34495e", [
        ("The Hindu", f"{H}/sci-tech/feeder/default.rss"),
    ], 3),
    ("🏏", "Sports", "#e67e22", [
        ("The Hindu", f"{H}/sport/feeder/default.rss"),
    ], 3),
]

def clean(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()

def shorten(s, n=450):
    if len(s) <= n:
        return s
    cut = s[:n]
    i = cut.rfind(". ")
    if i > 150:
        return cut[:i + 1]
    return cut.rsplit(" ", 1)[0] + "…"

def pub(entry):
    try:
        return datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
    except Exception:
        return None

def get_stories(feeds, limit, seen):
    pool = []
    for source, url in feeds:
        try:
            parsed = feedparser.parse(url)
        except Exception as ex:
            print("Feed failed:", url, ex)
            continue
        if not parsed.entries:
            print("No entries:", url)
        for e in parsed.entries:
            t = pub(e)
            if t and t < cutoff:
                continue
            head = clean(e.get("title", ""))
            if not head:
                continue
            summ = clean(e.get("summary", "") or e.get("description", ""))
            if summ.lower().startswith(head.lower()[:40]) or len(summ) < 40:
                summ = ""
            pool.append((t or datetime.now(timezone.utc), head, shorten(summ), source))
    pool.sort(key=lambda x: x[0], reverse=True)
    out = []
    for t, head, summ, source in pool:
        key = re.sub(r"\W+", "", head.lower())[:50]
        if key in seen:
            continue
        seen.add(key)
        out.append((head, summ, source))
        if len(out) >= limit:
            break
    return out

e = html.escape
seen = set()
body = ""
text = f"Morning Brief - {today}\n"

for emoji, title, colour, feeds, limit in SECTIONS:
    stories = get_stories(feeds, limit, seen)
    if not stories:
        continue
    text += f"\n== {title} ==\n"
    items = ""
    for head, summ, source in stories:
        summ_html = (f'<div style="font-size:14px;line-height:1.6;color:#333;margin-top:6px;">{e(summ)}</div>'
                     if summ else "")
        items += f"""
        <tr><td style="padding:14px 0;border-bottom:1px solid #eeeeee;">
          <div style="font-size:16px;font-weight:700;color:#1a1a1a;line-height:1.35;">{e(head)}</div>
          {summ_html}
          <div style="color:#999;font-size:12px;margin-top:6px;">{e(source)}</div>
        </td></tr>"""
        text += f"\n* {head}\n{summ}\n({source})\n"
    body += f"""
    <tr><td style="padding:22px 24px 4px 24px;">
      <div style="border-left:5px solid {colour};padding-left:10px;font-size:19px;font-weight:700;color:{colour};">{emoji} {e(title)}</div>
      <table width="100%" cellpadding="0" cellspacing="0" style="margin-top:4px;">{items}</table>
    </td></tr>"""

if not body:
    raise SystemExit("No stories fetched from any feed")

page = f"""<!DOCTYPE html>
<html><body style="margin:0;padding:0;background-color:#f0f2f5;font-family:Segoe UI,Arial,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background-color:#f0f2f5;padding:20px 0;">
<tr><td align="center">
  <table width="660" cellpadding="0" cellspacing="0" style="max-width:660px;width:100%;background-color:#ffffff;border-radius:10px;overflow:hidden;">
    <tr><td style="background-color:#1e3c72;padding:28px 24px;">
      <div style="color:#ffffff;font-size:26px;font-weight:700;">☀️ Morning Brief</div>
      <div style="color:#cfd9ee;font-size:14px;margin-top:6px;">{today} · Tamil Nadu &amp; India</div>
    </td></tr>
    {body}
    <tr><td style="padding:24px;text-align:center;color:#999999;font-size:12px;">
      Headlines and summaries from publishers' RSS feeds. Generated {now.strftime('%I:%M %p')} IST.
    </td></tr>
  </table>
</td></tr></table>
</body></html>"""

msg = MIMEMultipart("alternative")
msg["Subject"] = f"☀️ Morning Brief · {now.strftime('%d %b')} · Tamil Nadu & India"
msg["From"] = os.environ["GMAIL_USER"]
msg["To"] = os.environ["GMAIL_USER"]
msg.attach(MIMEText(text, "plain"))
msg.attach(MIMEText(page, "html"))

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
    s.login(os.environ["GMAIL_USER"], os.environ["GMAIL_APP_PASSWORD"])
    s.send_message(msg)
