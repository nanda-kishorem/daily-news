import feedparser, smtplib, os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

FEEDS = {
    "Tamil Nadu": "https://news.google.com/rss/search?q=Tamil+Nadu+when:1d&hl=en-IN&gl=IN&ceid=IN:en",
    "India - Politics": "https://news.google.com/rss/search?q=India+politics+when:1d&hl=en-IN&gl=IN&ceid=IN:en",
    "India - Finance": "https://news.google.com/rss/search?q=India+economy+OR+sensex+OR+RBI+when:1d&hl=en-IN&gl=IN&ceid=IN:en",
    "India - Top News": "https://news.google.com/rss/search?q=India+headlines+when:1d&hl=en-IN&gl=IN&ceid=IN:en",
}

html = "<h2>Your Morning Brief</h2>"
for section, url in FEEDS.items():
    html += f"<h3>{section}</h3><ul>"
    for e in feedparser.parse(url).entries[:6]:
        html += f'<li><a href="{e.link}">{e.title}</a></li>'
    html += "</ul>"

msg = MIMEMultipart("alternative")
msg["Subject"] = "Morning Brief: Tamil Nadu & India"
msg["From"] = os.environ["GMAIL_USER"]
msg["To"] = os.environ["GMAIL_USER"]
msg.attach(MIMEText(html, "html"))

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
    s.login(os.environ["GMAIL_USER"], os.environ["GMAIL_APP_PASSWORD"])
    s.send_message(msg)
