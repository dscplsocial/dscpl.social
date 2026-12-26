import json, re, os, sys
SITE = sys.argv[1]; SECTIONS = json.load(open(sys.argv[2]))

CSS = """
@font-face{font-family:"Cormorant Garamond";font-weight:500;font-display:swap;src:url(/fonts/cormorant-garamond-latin-500-normal.woff2) format("woff2")}
@font-face{font-family:"Cormorant Garamond";font-style:italic;font-weight:500;font-display:swap;src:url(/fonts/cormorant-garamond-latin-500-italic.woff2) format("woff2")}
@font-face{font-family:"Inter Tight";font-weight:400;font-display:swap;src:url(/fonts/inter-tight-latin-400-normal.woff2) format("woff2")}
@font-face{font-family:"Inter Tight";font-weight:600;font-display:swap;src:url(/fonts/inter-tight-latin-600-normal.woff2) format("woff2")}
:root{--ink:#101820;--ink2:#2B3D4F;--mute:#3A4F62;--navy:#142131;--deep:#2F4A63;--horizon:#7394AC;--mist:#B8D0DE;--ice:#F0F5F7;--sand:#C2A47A;--bg:#DAE3E9;
--sans:"Helvetica Neue",Helvetica,"Inter Tight",Arial,sans-serif;--serif:"Cormorant Garamond",Georgia,serif}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 var(--sans);-webkit-font-smoothing:antialiased}
a{color:var(--deep);text-underline-offset:3px}
a:hover{color:var(--navy)}
.wrap{max-width:760px;margin:0 auto;padding:0 24px}
header.top{padding:22px 0;border-bottom:1px solid rgba(20,33,49,.12)}
header.top .wrap{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}
.brand{font:600 26px/1 var(--sans);letter-spacing:-.04em;color:var(--navy);text-decoration:none}
nav.main{display:flex;gap:18px;flex-wrap:wrap;font-size:15px}
nav.main a{color:var(--ink2);text-decoration:none}
nav.main a:hover,nav.main a[aria-current]{color:var(--navy);text-decoration:underline}
main{padding:48px 0 72px}
h1{font:500 clamp(40px,7vw,60px)/1.05 var(--serif);color:var(--navy);margin:0 0 12px;letter-spacing:-.01em}
h2{font:500 32px/1.15 var(--serif);color:var(--navy);margin:48px 0 12px}
h3{font:600 18px/1.35 var(--sans);color:var(--navy);margin:32px 0 8px}
p,li{color:var(--ink2)}
ul,ol{padding-left:22px}
li{margin:6px 0} li>p{margin:0}
.lede{font-size:20px;color:var(--mute);max-width:36em}
.note{background:var(--ice);border-left:3px solid var(--sand);padding:12px 16px;border-radius:6px;font-size:15px}
.crisis{background:var(--navy);color:var(--ice);padding:16px 20px;border-radius:12px;margin:32px 0}
.crisis p,.crisis a{color:var(--ice);margin:0}
table{border-collapse:collapse;width:100%;font-size:15px;margin:12px 0}
th,td{border:1px solid rgba(20,33,49,.15);padding:8px 10px;text-align:left;vertical-align:top}
th{background:var(--ice);color:var(--navy)}
.hero{display:grid;gap:28px;align-items:center}
@media(min-width:720px){.hero{grid-template-columns:1.4fr 1fr}}
.hero img{width:100%;max-width:260px;border-radius:22%;box-shadow:0 20px 50px rgba(20,33,49,.25);justify-self:center}
.cards{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));margin-top:36px}
.card{background:rgba(255,255,255,.55);border:1px solid rgba(255,255,255,.8);border-radius:14px;padding:18px}
.card h3{margin:0 0 6px}
.card p{margin:0;font-size:15px}
.badge{display:inline-block;background:var(--navy);color:var(--ice);padding:12px 20px;border-radius:999px;font-weight:600;font-size:15px;text-decoration:none;margin-top:8px}
.codebox{font:600 34px/1.2 var(--sans);letter-spacing:.12em;color:var(--navy);background:var(--ice);border-radius:14px;padding:18px 22px;margin:8px 0 20px;display:inline-block;overflow-wrap:anywhere;user-select:all;-webkit-user-select:all}
[hidden]{display:none!important}
footer{border-top:1px solid rgba(20,33,49,.12);padding:28px 0 48px;font-size:14px;color:var(--mute)}
footer .links{display:flex;gap:16px;flex-wrap:wrap;margin-bottom:10px}
footer a{color:var(--mute)}
"""

NAV = [("/", "Home"), ("/support/", "Support"), ("/safety/", "Child safety"), ("/guidelines/", "Guidelines"), ("/privacy/", "Privacy"), ("/terms/", "Terms")]
FOOT = NAV[1:] + [("/delete-account/", "Delete your account")]

def page(path, title, desc, body, head=""):
    cur = path
    nav = ''.join(f'<a href="{h}"{" aria-current=page" if h==cur else ""}>{t}</a>' for h,t in NAV[1:])
    foot = ''.join(f'<a href="{h}">{t}</a>' for h,t in FOOT)
    full_title = "dscpl.s" if title == "dscpl.s" else f"{title} · dscpl.s"
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{full_title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#DAE3E9">
<link rel="icon" href="/favicon.png">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
<meta property="og:title" content="{full_title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="https://dscpl.social/img/icon-512.png">
<link rel="stylesheet" href="/style.css">{head}
</head>
<body>
<header class="top"><div class="wrap"><a class="brand" href="/">dscpl.s</a><nav class="main" aria-label="Main">{nav}</nav></div></header>
<main><div class="wrap">
{body}
</div></main>
<footer><div class="wrap"><div class="links">{foot}</div>
<p>dscpl.s is run by 1T412NETWORK LLC, PO Box 184, Freeport, FL 32439. <a href="mailto:hello@dscpl.social">hello@dscpl.social</a></p>
<p>&copy; 2026 1T412NETWORK LLC. dscpl.s is a trademark of 1T412NETWORK LLC.</p></div></footer>
</body>
</html>
"""
    d = os.path.join(SITE, path.strip('/'))
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w').write(html)

CRISIS = '<div class="crisis" role="note"><p><strong>In danger? Call <a href="tel:911">911</a>.</strong> In crisis? Call or text <a href="tel:988">988</a>. A child being hurt? In Florida, call the Florida Abuse Hotline at <a href="tel:18009622873">1-800-962-2873</a>. Anywhere else, call Childhelp at <a href="tel:18004224453">1-800-422-4453</a>.</p></div>'

def clean(s):
    # drop the drafting note paragraph(s) in italics at the top
    s = re.sub(r'^<p><em>These five agreements.*?</p>', '', s)
    return s

terms = clean(SECTIONS["Terms of Service"])
privacy = SECTIONS["Privacy Policy"]
guide = SECTIONS["Community Guidelines"]
# guidelines ends with a bold crisis paragraph; replace with styled crisis box
guide = re.sub(r'<p><strong>In danger\?.*?</p>$', '', guide) + CRISIS

open(os.path.join(SITE,'style.css'),'w').write(CSS.strip()+"\n")

# Home
page("/", "dscpl.s", "A free discipleship app where every generation can track their gifts, grow daily, and become disciples who make disciples.", """
<section class="hero">
<div>
<h1>Grow daily. Make disciples.</h1>
<p class="lede">dscpl.s is a free app where every generation can track their gifts, grow daily, and become disciples who make disciples.</p>
<p><span class="badge">Coming soon to the App Store</span></p>
</div>
<img src="/img/icon-512.png" alt="dscpl.s app icon" width="260" height="260">
</section>
<div class="cards">
<div class="card"><h3>5 Key Understandings</h3><p>Rate yourself on Love, Example, Hope, Youth and Faith, and watch your results change over the months.</p></div>
<div class="card"><h3>Grow every day</h3><p>Short daily lessons on Word, Worship, Prayer, Fasting, Community, Holy Spirit and the Armor of God.</p></div>
<div class="card"><h3>Sharpen each other</h3><p>Firestarters and verse posts with your youth group, with every post reviewed first.</p></div>
<div class="card"><h3>Safe for students</h3><p>Students join with a church code and a parent's consent. No private messages between adults and students.</p></div>
</div>
<h2>For churches and youth ministers</h2>
<p>dscpl.s works through your youth group. Each church signs a partner agreement, gets a group code, and screens its own leaders. Interested? Email <a href="mailto:hello@dscpl.social">hello@dscpl.social</a>.</p>
""")

page("/terms/", "Terms of Use", "The terms for using the dscpl.s app and dscpl.social.", "<h1>Terms of Use</h1>\n" + terms)
page("/privacy/", "Privacy Policy", "How dscpl.s collects, uses and protects your information, including students' information.", "<h1>Privacy Policy</h1>\n" + privacy)
page("/guidelines/", "Community Guidelines", "The guidelines everyone on dscpl.s agrees to.", "<h1>Community Guidelines</h1>\n" + guide)

page("/safety/", "Child safety", "How dscpl.s keeps students safe, and how to report a concern.", """
<h1>Child safety</h1>
<p class="lede">dscpl.s serves students 13 to 17, so keeping them safe comes first in how the app is built and run.</p>
""" + CRISIS + """
<h2>How students are protected</h2>
<ul>
<li>No one under 13 can create an account. Students join only with a youth group code from their church, a leader lets each person into the group, and a parent or guardian must agree before posting and messaging turn on.</li>
<li>dscpl.s doesn't allow private messages between adults and students. Adults may never ask a student to move a conversation to texting, social media or another app.</li>
<li>In youth-group spaces, adults post announcements only.</li>
<li>Every adult we approve as a mentor, leader or moderator passes identity and background checks and signs our Mentor and Leader Agreement first.</li>
<li>Each church that runs youth groups on dscpl.s signs our Church Partner Agreement and screens its own youth leaders under its own child safety policy.</li>
<li>Posts are reviewed before others see them, and anyone can report a post, message or person, or block anyone, from inside the app.</li>
</ul>
<h2>Our standards against child sexual abuse and exploitation</h2>
<p>dscpl.s has zero tolerance for child sexual abuse material (CSAM) and for any sexualization, grooming or exploitation of minors. We remove such content, close the accounts involved, and report apparent child sexual abuse material, child sex trafficking and enticement of minors to the National Center for Missing and Exploited Children (NCMEC), as federal law requires. We report suspected child abuse to the Florida Abuse Hotline and law enforcement when the law requires it or someone may be in danger.</p>
<h2>How to report a concern</h2>
<ul>
<li><strong>In the app:</strong> tap Report on any post, message, Firestarter or profile. We aim to review reports within 24 hours.</li>
<li><strong>By email:</strong> <a href="mailto:safety@dscpl.social">safety@dscpl.social</a> reaches our safety contact directly.</li>
<li><strong>If someone is in danger now,</strong> call 911 first.</li>
</ul>
<p>Read more in our <a href="/guidelines/">Community Guidelines</a>, <a href="/terms/">Terms of Use</a> and <a href="/privacy/">Privacy Policy</a>.</p>
""")

page("/support/", "Support", "Get help with dscpl.s.", """
<h1>Support</h1>
<p class="lede">Questions, problems or ideas? We read every message.</p>
<ul>
<li><strong>Help with the app:</strong> <a href="mailto:support@dscpl.social">support@dscpl.social</a></li>
<li><strong>A safety concern:</strong> <a href="mailto:safety@dscpl.social">safety@dscpl.social</a> or <a href="/safety/">see how to report</a></li>
<li><strong>Churches, partners and everything else:</strong> <a href="mailto:hello@dscpl.social">hello@dscpl.social</a></li>
</ul>
<h2>Common questions</h2>
<h3>How do I sign in?</h3>
<p>Enter your email in the app and we'll send you a 6-digit code. No password needed. If the code doesn't arrive, check your spam folder or wait a minute and ask for a new one.</p>
<h3>How does a student join?</h3>
<p>Students 13 to 17 join with a youth group code from their church, and a leader there lets them into the group. We then email their parent or guardian, and posting and messaging stay off until the parent or guardian agrees.</p>
<h3>Is dscpl.s free?</h3>
<p>Yes. There are no ads and nothing to buy.</p>
<h3>How do I delete my account?</h3>
<p>See <a href="/delete-account/">Delete your account</a>.</p>
<p>Mail: 1T412NETWORK LLC, PO Box 184, Freeport, FL 32439.</p>
""")

page("/delete-account/", "Delete your account", "How to delete your dscpl.s account and what happens to your information.", """
<h1>Delete your account</h1>
<p class="lede">You can delete your dscpl.s account at any time.</p>
<h2>In the app</h2>
<ol>
<li>Open dscpl.s and go to your Profile.</li>
<li>Scroll to the bottom and tap <strong>Delete account</strong>.</li>
<li>Tap <strong>Delete account</strong> again to confirm. This can't be undone.</li>
</ol>
<p>A parent or guardian can also delete their teen's account from the parent screen in the app.</p>
<h2>By email</h2>
<p>Email <a href="mailto:hello@dscpl.social?subject=Delete%20my%20account">hello@dscpl.social</a> from the address you sign in with and ask us to delete your account. We'll confirm when it's done.</p>
<h2>What happens to your information</h2>
<ul>
<li>When you delete your account, we delete your information within 30 days. Backups expire within 35 days after that.</li>
<li>We keep parent consent, screening and safety records longer, because abuse claims can be filed years after a student turns 18, and we keep reports to the National Center for Missing and Exploited Children for at least one year, as the law requires.</li>
</ul>
<p>Details are in our <a href="/privacy/">Privacy Policy</a>.</p>
""")

# The pages the app's QR codes open. The code sits after the #, so it never reaches the server.
NOINDEX = '\n<meta name="robots" content="noindex">\n<meta name="referrer" content="no-referrer">'

def scan_page(path, title, desc, intro, kind, steps):
    page(path, title, desc, f"""
<h1>{title}</h1>
<p class="lede">{intro}</p>
<div id="has" hidden>
<p id="show" hidden>Your group code<br><span class="codebox" id="code"></span></p>
<p><a class="badge" id="open" href="/">Open dscpl.s</a></p>
</div>
<p class="note" id="none">Scan the QR code your youth leader is showing, or ask them for your group code.</p>
<h2>Don't have the app yet?</h2>
{steps}
<p>Students 13 to 17 need a parent or guardian to agree before posting and messaging turn on. Read about <a href="/safety/">child safety</a> and <a href="/privacy/">privacy</a>.</p>
<script>
(function () {{
  function read() {{
    var code = location.hash.slice(1), ok = /^[A-Za-z0-9]{{4,16}}$/.test(code);
    document.getElementById('has').hidden = !ok;
    document.getElementById('none').hidden = ok;
    if (!ok) return;
    document.getElementById('open').href = 'dscpls://{kind}/' + code;
    if ('{kind}' === 'join') {{
      document.getElementById('code').textContent = code.toUpperCase();
      document.getElementById('show').hidden = false;
    }}
  }}
  addEventListener('hashchange', read);
  read();
}})();
</script>
""", NOINDEX)

scan_page("/join/", "Join your group", "Join your youth group on dscpl.s.", "Your youth group is on dscpl.s. Open the app to join them.", "join",
    "<p>dscpl.s is coming soon to the App Store. Once you have it, create your account and type your group code, or scan the QR code again. A leader lets each person into the group.</p>")
scan_page("/here/", "Check in", "Check in with your youth group on dscpl.s.", "Open the app to let your group know you're here.", "here",
    "<p>dscpl.s is coming soon to the App Store. Ask your leader how to get set up.</p>")

# 404
page("/404-tmp/", "Page not found", "Page not found.", '<h1>Page not found</h1><p>That page isn\'t here. <a href="/">Go to the home page</a>.</p>')
os.replace(os.path.join(SITE,'404-tmp','index.html'), os.path.join(SITE,'404.html')); os.rmdir(os.path.join(SITE,'404-tmp'))
open(os.path.join(SITE,'CNAME'),'w').write('dscpl.social\n')
open(os.path.join(SITE,'robots.txt'),'w').write('User-agent: *\nAllow: /\nSitemap: https://dscpl.social/sitemap.xml\n')
urls = ['', 'support/', 'safety/', 'guidelines/', 'privacy/', 'terms/', 'delete-account/']
open(os.path.join(SITE,'sitemap.xml'),'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>https://dscpl.social/{u}</loc></url>\n' for u in urls) + '</urlset>\n')
open(os.path.join(SITE,'.nojekyll'),'w').write('')
print('built')
