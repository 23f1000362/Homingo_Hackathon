"""Shared styling, animated SVG art and small UI components."""
import base64, html, io
import streamlit as st
import db


def esc(x):
    return html.escape(str(x if x is not None else ""))


def H(s):
    """Collapse a multi-line HTML template to one line so Markdown never treats it as a code block."""
    return "".join(line.strip() for line in s.strip().splitlines())


def svg_img(svg, cls="", alt=""):
    return f"<img class='{cls}' alt='{alt}' src='data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}'/>"


# ------------------------------------------------------------------ CSS
BASE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600;9..40,700;9..40,800&display=swap');
:root{--ink:#24182C;--mut:#6F6379;--berry:#B5306A;--berry2:#9C2659;--plum:#6B4C8A;--bg:#F4F1F6;--line:#E6E0EA;--tint:#F9E3EC;--lav:#EFE6F5;--ok:#2E8B6A}
html,body,.stApp,button,input,textarea,select{font-family:'DM Sans',system-ui,sans-serif!important}
.stApp{background:radial-gradient(900px 520px at 92% -10%,#EADCF3 0,transparent 60%),radial-gradient(700px 420px at -10% 8%,#FBE6EF 0,transparent 55%),var(--bg)}
.block-container{max-width:1180px;padding-top:1rem;padding-bottom:7rem}
h1,h2,h3,h4{font-family:'DM Sans',sans-serif!important;color:var(--ink);letter-spacing:-.03em;font-weight:700}
#MainMenu,footer{visibility:hidden}
[data-testid="stHeaderActionElements"],h1 a.stHeadingAction,h2 a.stHeadingAction,h3 a.stHeadingAction,h4 a.stHeadingAction,h5 a.stHeadingAction,h6 a.stHeadingAction{display:none!important}
[data-testid="stHeader"]{background:transparent}
[data-testid="stMain"],section.main{scroll-behavior:smooth}
[data-testid="stSidebar"]{background:#fff;border-right:1px solid var(--line)}
@keyframes up{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:none}}
@keyframes pop{0%{transform:scale(.94);opacity:0}100%{transform:scale(1);opacity:1}}
@keyframes float{50%{transform:translateY(-12px)}}
@keyframes shift{50%{background-position:100% 50%}}
@keyframes grow{from{width:0}}
@keyframes line{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes blob{50%{transform:translate(18px,-14px) scale(1.06)}}
.reveal{animation:up .8s both}
@supports (animation-timeline:view()){.reveal{animation:up linear both;animation-timeline:view();animation-range:entry 0% cover 26%}}
.small{color:var(--mut);font-size:.88rem}
.avatar{display:inline-grid;place-items:center;border-radius:50%;object-fit:cover;background:linear-gradient(135deg,#B5306A,#6B4C8A);color:#fff;font-weight:700;border:3px solid #fff;box-shadow:0 6px 18px rgba(60,30,80,.18)}
/* notices */
.note{display:flex;gap:14px;align-items:flex-start;border-radius:16px;padding:14px 18px;margin:10px 0;border:1px solid;animation:pop .35s both;box-shadow:0 8px 22px rgba(60,30,80,.06)}
.note .ic{flex:none;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;font-weight:800;color:#fff;font-size:1.05rem}
.note b{display:block;color:var(--ink);font-size:1rem}
.note p{margin:2px 0 0;color:var(--mut);font-size:.92rem;line-height:1.45}
.note.error{background:#FDF0F5;border-color:#F3C3D6}.note.error .ic{background:var(--berry)}
.note.success{background:#EAF7F0;border-color:#BFE3D0}.note.success .ic{background:var(--ok)}
.note.warn{background:#FFF6E3;border-color:#F0D9A0}.note.warn .ic{background:#D9971B}
.note.info{background:#F1EBF8;border-color:#D8C8EA}.note.info .ic{background:var(--plum)}
.note.lock{background:linear-gradient(135deg,#FDF0F5,#F1EBF8);border-color:#E3C5DA;padding:22px 24px}
.note.lock .ic{background:linear-gradient(135deg,#B5306A,#6B4C8A);width:46px;height:46px;font-size:1.3rem}
.note.lock b{font-size:1.15rem}
/* pills, chips, tags */
.pill{display:inline-block;padding:2px 10px;border-radius:999px;font-size:.74rem;font-weight:700}
.pill.ok{color:#1F6B4A;background:#E1F3EA}.pill.warn{color:#8A5A00;background:#FBEFD0}
.pill.bad{color:#A02B5F;background:#FBE4EE}.pill.idle{color:#6F6379;background:#EEE8F2}
.chip{display:inline-block;background:var(--tint);color:#A02B5F;border-radius:999px;padding:3px 12px;font-size:.78rem;font-weight:700}
.chip.alt{background:var(--lav);color:var(--plum)}
.tag{display:inline-block;background:var(--tint);color:#A02B5F;border-radius:999px;padding:3px 12px;margin:2px 6px 2px 0;font-size:.82rem;font-weight:600}
/* cards, metrics */
div[data-testid="stMetric"]{background:#fff;border:1px solid var(--line);border-radius:16px;padding:14px 18px;box-shadow:0 6px 20px rgba(60,30,80,.05);transition:transform .2s,box-shadow .2s}
div[data-testid="stMetric"]:hover{transform:translateY(-3px);box-shadow:0 12px 28px rgba(60,30,80,.12)}
[class*="st-key-card"]{background:#fff;border:1px solid var(--line);border-radius:16px;padding:14px 18px;transition:transform .2s,box-shadow .2s}
[class*="st-key-card"]:hover{transform:translateY(-2px);box-shadow:0 10px 26px rgba(60,30,80,.09)}
.panel{background:#fff;border:1px solid var(--line);border-radius:20px;padding:20px 22px;box-shadow:0 8px 26px rgba(60,30,80,.06)}
.hello{display:flex;gap:18px;align-items:center;background:#fff;border:1px solid var(--line);border-radius:24px;padding:20px 26px;margin-bottom:16px;box-shadow:0 10px 30px rgba(60,30,80,.07);position:relative;overflow:hidden}
.hello:after{content:"";position:absolute;right:-40px;top:-60px;width:210px;height:210px;border-radius:50%;background:radial-gradient(circle,#F9D6E6,transparent 70%);animation:blob 9s ease-in-out infinite}
.hello h1{margin:0;font-size:2rem}.hello p{margin:2px 0 0;color:var(--mut)}
.hello .htxt{flex:1;z-index:1}.hello .hchips{z-index:1;display:flex;gap:8px;flex-wrap:wrap}
.st-key-hellobox{position:relative}
.st-key-streak_btn{position:relative;top:9px}
.st-key-hchips2{position:absolute;right:26px;top:calc(50% - 8px);transform:translateY(-50%);z-index:5;width:auto!important;flex-wrap:nowrap}
.st-key-hchips2>div{width:auto!important;flex:0 0 auto!important}
.st-key-hchips2 p{margin:0!important}
.st-key-hchips2 .chip{display:inline-block;padding:3px 12px;font-size:.78rem;line-height:1.5}
.st-key-streak_btn button{background:var(--tint)!important;color:#A02B5F!important;border:0!important;border-radius:999px!important;min-height:0!important;padding:3px 12px!important;font-size:.78rem;font-weight:700;line-height:1.5;box-shadow:none!important;white-space:nowrap}
.st-key-streak_btn button *{color:#A02B5F!important;font-weight:700;margin:0;line-height:1.5}
.st-key-streak_btn button:hover{transform:translateY(-1px);filter:brightness(.97)}
@media(max-width:700px){.st-key-hchips2{position:static;transform:none;margin:-6px 0 10px}}
.phead{display:flex;gap:20px;align-items:center;background:#fff;border:1px solid var(--line);border-radius:24px;padding:22px 26px;margin-bottom:14px;box-shadow:0 10px 30px rgba(60,30,80,.07)}
.phead h2{margin:0}.phead p{margin:2px 0;color:var(--mut)}
/* buttons */
.stButton>button,.stFormSubmitButton>button,.stDownloadButton>button{border-radius:999px;border:1px solid var(--line);padding:.45rem 1.15rem;font-weight:600;transition:all .2s;background:#fff}
.stButton>button:hover,.stDownloadButton>button:hover{transform:translateY(-1px);border-color:var(--berry);color:var(--berry)}
.stButton>button[kind="primary"],.stFormSubmitButton>button[kind="primaryFormSubmit"],.stFormSubmitButton>button[kind="primary"]{background:linear-gradient(120deg,#B5306A,#8A3A94);color:#fff;border-color:transparent;box-shadow:0 8px 18px rgba(181,48,106,.28)}
.stButton>button[kind="primary"]:hover,.stFormSubmitButton>button:hover{filter:brightness(1.06);color:#fff}
[data-baseweb="input"],[data-baseweb="textarea"],[data-baseweb="select"]>div{border-radius:12px!important}
/* nav bar / toggles */
[data-testid="stButtonGroup"]{background:#fff;border:1px solid var(--line);border-radius:999px;padding:5px;box-shadow:0 6px 22px rgba(60,30,80,.07);gap:2px}
[data-testid="stButtonGroup"] button{border:0!important;border-radius:999px!important;background:transparent!important;color:var(--mut)!important;font-weight:600;padding:.4rem 1.1rem;transition:all .2s}
[data-testid="stButtonGroup"] button:hover{color:var(--berry)!important;background:var(--tint)!important}
[data-testid="stButtonGroup"] button[kind$="Active"],[data-testid="stButtonGroup"] button[aria-checked="true"],[data-testid="stButtonGroup"] button[aria-pressed="true"]{background:linear-gradient(120deg,#B5306A,#8A3A94)!important;color:#fff!important;box-shadow:0 6px 16px rgba(181,48,106,.35)}
[data-testid="stToggle"] label p{font-weight:600}
/* chat */
[data-testid="stChatMessage"]{background:#fff;border:1px solid var(--line);border-radius:20px;padding:14px 18px;margin-bottom:12px;animation:up .35s both;box-shadow:0 4px 16px rgba(60,30,80,.04)}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){background:#F3EBF8;border-color:#E3D3F0}
[data-testid="stChatInput"]{border-radius:999px;border:1px solid var(--line);box-shadow:0 10px 34px rgba(60,30,80,.14);background:#fff}
[data-testid="stBottom"]>div{background:transparent}
/* auth card */
.st-key-authcard{background:#fff;border:1px solid var(--line);border-radius:26px;padding:20px 26px;box-shadow:0 18px 50px rgba(60,30,80,.10);animation:up .6s both}
.st-key-authcard .stFormSubmitButton button{width:100%}
.st-key-to_forgot button,.st-key-back_signin button{border:0;background:transparent;color:var(--berry);padding:0;box-shadow:none}
.illus{background:#fff;border:1px solid var(--line);border-radius:30px;padding:22px;text-align:center;box-shadow:0 18px 50px rgba(60,30,80,.10);animation:up .7s .15s both}
.illus img{width:100%;border-radius:22px}
/* brand + landing */
.brand{display:inline-flex;align-items:center;gap:8px}.brand b{font-size:1.25rem;letter-spacing:-.03em;color:var(--ink)}.brand img.lg{width:34px;height:34px}
.st-key-topnav{background:rgba(244,241,246,.88);backdrop-filter:blur(12px);border-bottom:1px solid var(--line);padding:6px 4px;border-radius:0 0 18px 18px}
div:has(>.st-key-topnav){position:sticky;top:0;z-index:99}
.st-key-nav_login button,.st-key-nav_signup button{white-space:nowrap}
.navlinks{display:flex;gap:2px;justify-content:center;flex-wrap:wrap}
.navlinks a{color:var(--ink);font-weight:600;text-decoration:none;padding:7px 14px;border-radius:999px;transition:all .2s;font-size:.95rem}
.navlinks a:hover{background:var(--tint);color:var(--berry)}
.sec{padding:70px 0 10px;scroll-margin-top:84px}
.sec h2{font-size:2.3rem;margin:.3rem 0 .4rem}.sec .lead{color:var(--mut);font-size:1.08rem;max-width:640px}
.eyebrow{display:inline-block;color:var(--berry);font-weight:800;letter-spacing:.12em;font-size:.76rem;text-transform:uppercase}
.hero2 h1{font-size:3.7rem;line-height:1.02;margin:.7rem 0 .8rem}
.hero2 p.lead{color:var(--mut);font-size:1.15rem;max-width:520px}
.grad{background:linear-gradient(120deg,#B5306A,#6B4C8A);-webkit-background-clip:text;background-clip:text;color:transparent}
.heroart{animation:float 7s ease-in-out infinite}.heroart img{width:100%;filter:drop-shadow(0 24px 40px rgba(107,76,138,.25))}
.ghost{color:var(--plum);font-weight:700;text-decoration:none;display:inline-block;margin-top:6px}
.ghost:hover{color:var(--berry)}
.strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;margin-top:30px}
.strip div{background:#fff;border:1px solid var(--line);border-radius:18px;padding:16px 18px;text-align:center;animation:up .8s both}
.strip b{display:block;font-size:1.6rem;color:var(--berry);letter-spacing:-.03em}.strip span{color:var(--mut);font-size:.88rem}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:18px;margin-top:26px}
.fcard{background:#fff;border:1px solid var(--line);border-radius:22px;padding:22px;transition:transform .25s,box-shadow .25s;position:relative;overflow:hidden}
.fcard:hover{transform:translateY(-6px);box-shadow:0 18px 38px rgba(60,30,80,.13)}
.fcard img.ico{width:54px;height:54px;margin-bottom:6px}
.fcard b{display:block;font-size:1.08rem;margin:6px 0 4px;color:var(--ink)}.fcard span{color:var(--mut);font-size:.93rem;line-height:1.5}
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;position:relative;margin-top:34px}
.steps:before{content:"";position:absolute;top:27px;left:12%;right:12%;height:3px;border-radius:3px;background:linear-gradient(90deg,#B5306A,#6B4C8A);transform-origin:left;animation:line 1.6s .2s both}
.step{text-align:center;position:relative;animation:up .8s both}
.step .n{width:56px;height:56px;margin:0 auto 12px;border-radius:50%;display:grid;place-items:center;background:#fff;border:3px solid var(--berry);color:var(--berry);font-weight:800;font-size:1.2rem;box-shadow:0 8px 20px rgba(181,48,106,.2)}
.step b{display:block;font-size:1.05rem}.step span{color:var(--mut);font-size:.92rem}
@media(max-width:820px){.steps{grid-template-columns:1fr}.steps:before{display:none}.hero2 h1{font-size:2.6rem}}
.bubble{background:#fff;border:1px solid var(--line);border-radius:20px 20px 20px 6px;padding:14px 18px;margin:12px 0;max-width:560px;box-shadow:0 8px 22px rgba(60,30,80,.06);animation:up .8s both}
.bubble em{display:block;font-style:normal;font-weight:800;font-size:.72rem;letter-spacing:.1em;color:var(--berry);margin-bottom:4px}
.proof{background:#fff;border:1px solid var(--line);border-radius:24px;padding:24px;box-shadow:0 14px 40px rgba(60,30,80,.09)}
.proof .ph{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;gap:10px}
.prow{display:grid;grid-template-columns:90px 1fr 46px;align-items:center;gap:12px;margin:10px 0;font-size:.92rem}
.prow .bar{height:14px;background:#F0EAF4;border-radius:99px;overflow:hidden}.prow .bar i{display:block;height:100%;border-radius:99px;animation:grow 1.5s .3s both}
.prow em{font-style:normal;font-weight:800;text-align:right}
.usecard{background:linear-gradient(160deg,#fff,#F9F1F8);border:1px solid var(--line);border-radius:22px;padding:24px;transition:transform .25s}
.usecard:hover{transform:translateY(-5px)}.usecard b{font-size:1.1rem;display:block;margin-bottom:6px}.usecard span{color:var(--mut)}
details.faq{background:#fff;border:1px solid var(--line);border-radius:16px;padding:14px 20px;margin:10px 0;transition:box-shadow .2s}
details.faq[open]{box-shadow:0 10px 26px rgba(60,30,80,.09)}
details.faq summary{cursor:pointer;font-weight:700;color:var(--ink);list-style:none}
details.faq summary::-webkit-details-marker{display:none}
details.faq summary:after{content:"+";float:right;color:var(--berry);font-size:1.3rem;line-height:1}
details.faq[open] summary:after{content:"−"}details.faq p{color:var(--mut);margin:.6rem 0 0}
.cta{background:linear-gradient(120deg,#B5306A,#7A3C8F,#B5306A);background-size:220% 220%;animation:shift 12s ease infinite;color:#fff;border-radius:30px;padding:46px 30px;text-align:center;margin-top:60px;position:relative;overflow:hidden}
.cta h2{color:#fff;font-size:2.3rem;margin:0 0 6px}.cta p{margin:0;opacity:.92}
.cta:before,.cta:after{content:"";position:absolute;border-radius:50%;background:rgba(255,255,255,.12);animation:blob 8s ease-in-out infinite}
.cta:before{width:200px;height:200px;left:-60px;top:-70px}.cta:after{width:260px;height:260px;right:-80px;bottom:-110px;animation-delay:-3s}
.foot{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;color:var(--mut);font-size:.9rem;padding:30px 4px 6px}
.st-key-ctabox{background:linear-gradient(120deg,#B5306A,#7A3C8F,#B5306A);background-size:220% 220%;animation:shift 12s ease infinite;border-radius:30px;padding:46px 30px 40px;text-align:center;margin-top:60px;position:relative;overflow:hidden}
.st-key-ctabox>*{position:relative;z-index:1}
.st-key-ctabox h2{color:#fff!important;font-size:2.3rem;margin:0 0 6px;text-align:center}
.st-key-ctabox p{color:#fff!important;opacity:.92;text-align:center;margin:0 0 18px}
.st-key-ctabox:before,.st-key-ctabox:after{content:"";position:absolute;border-radius:50%;background:rgba(255,255,255,.12);animation:blob 8s ease-in-out infinite;pointer-events:none}
.st-key-ctabox:before{width:200px;height:200px;left:-60px;top:-70px}.st-key-ctabox:after{width:260px;height:260px;right:-80px;bottom:-110px;animation-delay:-3s}
.st-key-cta_signup button{background:#fff!important;color:#B5306A!important;border:0!important;font-weight:800;box-shadow:0 10px 24px rgba(0,0,0,.18)}
.st-key-ctabox .st-key-cta_signup button,.st-key-ctabox .st-key-cta_signup button *{color:#B5306A!important;margin:0;opacity:1;font-weight:800}
.st-key-ctabox .st-key-cta_signup button:hover,.st-key-ctabox .st-key-cta_signup button:hover *{color:#9C2659!important}
.st-key-cta_signup button:hover{transform:translateY(-2px) scale(1.03)}
"""

CALM_CSS = """
.stApp{background:radial-gradient(800px 480px at 95% -8%,#E4EFE9 0,transparent 60%),radial-gradient(700px 420px at -8% 6%,#EFE6F5 0,transparent 58%),#F6F4F8}
.studyhead{display:flex;align-items:center;gap:18px;background:linear-gradient(120deg,#FFFFFF,#F3EEF8);border:1px solid var(--line);border-radius:24px;padding:16px 24px;margin:6px 0 14px;box-shadow:0 8px 26px rgba(60,30,80,.06)}
.studyhead img{width:84px;height:84px;animation:float 6s ease-in-out infinite}.studyhead h2{margin:0;font-size:1.55rem}.studyhead p{margin:2px 0 0;color:var(--mut)}
[data-testid="stChatMessage"]{border-radius:22px}
"""
HIDE_SIDEBAR = "[data-testid='stSidebar'],[data-testid='stSidebarCollapsedControl'],[data-testid='collapsedControl']{display:none!important}"


def inject(sidebar=True, calm=False):
    css = BASE_CSS + (CALM_CSS if calm else "") + ("" if sidebar else HIDE_SIDEBAR)
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


# ------------------------------------------------------------------ SVG art
LOGO_SVG = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 40'><g stroke='#6B4C8A' stroke-width='2.4' stroke-linecap='round'><path d='M20 20L7 9M20 20L33 8M20 20L6 28M20 20L34 31M20 20V37'/></g><g fill='#E0A030'><circle cx='7' cy='9' r='3'/><circle cx='33' cy='8' r='3'/><circle cx='6' cy='28' r='3'/><circle cx='34' cy='31' r='3'/><circle cx='20' cy='37' r='2.6'/></g><circle cx='20' cy='20' r='8' fill='#B5306A'/><circle cx='17.5' cy='17.5' r='2.4' fill='#fff' opacity='.7'/></svg>"
LOGO = H("<span class='brand'>" + svg_img(LOGO_SVG, "lg", "NeuroSensei") + "<b>NeuroSensei</b></span>")

HERO_SVG = """<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 560 440'>
<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#C2417A'/><stop offset='1' stop-color='#6B4C8A'/></linearGradient>
<linearGradient id='sky' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#F3E4F5'/><stop offset='1' stop-color='#FCF1F5'/></linearGradient></defs>
<style>.cl{animation:dr 14s ease-in-out infinite alternate}.cl2{animation-duration:19s;animation-direction:alternate-reverse}.fl{animation:fl 5s ease-in-out infinite}.fl2{animation-delay:-1.7s}.fl3{animation-delay:-3.2s}.flag{transform-origin:335px 70px;animation:wv 2.2s ease-in-out infinite}@keyframes dr{to{transform:translateX(40px)}}@keyframes fl{50%{transform:translateY(-10px)}}@keyframes wv{50%{transform:scaleX(.8)}}text{font-family:system-ui,sans-serif;font-weight:700}</style>
<rect width='560' height='440' rx='30' fill='url(#sky)'/><circle cx='470' cy='72' r='34' fill='#FFE7B0' opacity='.85'/>
<g class='cl'><ellipse cx='110' cy='80' rx='46' ry='14' fill='#fff' opacity='.85'/><ellipse cx='140' cy='70' rx='30' ry='12' fill='#fff' opacity='.85'/></g>
<g class='cl cl2'><ellipse cx='360' cy='128' rx='40' ry='12' fill='#fff' opacity='.7'/></g>
<path d='M0 330L90 230l80 70 90-110 100 120 90-70 110 80v120H0z' fill='#DCC8EC'/>
<path d='M0 380l120-100 90 70 120-100 100 90 130-70v170H0z' fill='#B697D6'/>
<path d='M120 440L335 105 560 440z' fill='url(#g)'/>
<path d='M335 105l-29 45 16-7 13 15 15-16 16 8z' fill='#fff'/>
<path d='M170 410Q215 380 232 345T282 275T322 195T335 130' fill='none' stroke='#fff' stroke-width='3' stroke-dasharray='2 9' stroke-linecap='round'/>
<circle r='7' fill='#fff' stroke='#B5306A' stroke-width='3'><animateMotion dur='6s' repeatCount='indefinite' path='M170 410Q215 380 232 345T282 275T322 195T335 130'/></circle>
<line x1='335' y1='105' x2='335' y2='62' stroke='#24182C' stroke-width='3'/><path class='flag' d='M335 62l38 12-38 14z' fill='#FFD166'/>
<g class='fl'><rect x='30' y='150' width='176' height='54' rx='16' fill='#fff'/><circle cx='60' cy='177' r='13' fill='#2E8B6A'/><path d='M53 177l5 5 9-10' stroke='#fff' stroke-width='3' fill='none' stroke-linecap='round'/><text x='82' y='173' font-size='12' fill='#24182C'>Concept mastered</text><text x='82' y='190' font-size='11' fill='#6F6379'>Fresh questions: 3/3</text></g>
<g class='fl fl2'><rect x='372' y='196' width='162' height='52' rx='16' fill='#fff'/><text x='390' y='218' font-size='12' fill='#B5306A'>Retest in 24h</text><text x='390' y='235' font-size='11' fill='#6F6379'>Did it really stick?</text></g>
<g class='fl fl3'><rect x='36' y='300' width='186' height='46' rx='23' fill='#B5306A'/><text x='129' y='328' font-size='13' fill='#fff' text-anchor='middle'>Why does that happen?</text></g></svg>"""

LOGIN_SVG = """<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 420 280'><style>.b{animation:f 4s ease-in-out infinite}.b2{animation-delay:-1.3s}.b3{animation-delay:-2.6s}@keyframes f{50%{transform:translateY(-9px)}}text{font-family:sans-serif;font-weight:700}</style><rect width='420' height='280' rx='22' fill='#EFE6F5'/><circle cx='350' cy='50' r='60' fill='#F9E3EC'/><circle cx='60' cy='240' r='70' fill='#E4D6F0'/><rect x='110' y='80' width='200' height='125' rx='10' fill='#6B4C8A'/><rect x='120' y='90' width='180' height='105' rx='6' fill='#fff'/><rect x='135' y='108' width='90' height='8' rx='4' fill='#E6D3EE'/><rect x='135' y='126' width='130' height='8' rx='4' fill='#EFE6F5'/><rect x='135' y='144' width='70' height='8' rx='4' fill='#EFE6F5'/><circle cx='265' cy='168' r='16' fill='#B5306A'/><path d='M257 168l6 6 11-12' stroke='#fff' stroke-width='3.5' fill='none' stroke-linecap='round'/><path d='M90 205h240l-16 18H106z' fill='#4B3563'/><g class='b'><rect x='40' y='50' width='78' height='38' rx='19' fill='#B5306A'/><text x='79' y='74' fill='#fff' font-size='15' text-anchor='middle'>Why?</text></g><g class='b b2'><rect x='300' y='100' width='84' height='38' rx='19' fill='#fff' stroke='#E6E0EA'/><text x='342' y='124' fill='#6B4C8A' font-size='15' text-anchor='middle'>A = अ</text></g><g class='b b3'><circle cx='345' cy='205' r='22' fill='#2E8B6A'/><path d='M335 205l7 7 13-14' stroke='#fff' stroke-width='4' fill='none' stroke-linecap='round'/></g></svg>"""

STUDY_SVG = """<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 120'><style>.p{animation:w 2.4s ease-in-out infinite;transform-origin:92px 34px}@keyframes w{50%{transform:rotate(-9deg)}}.s{animation:t 3s ease-in-out infinite}@keyframes t{50%{opacity:.35}}</style><rect x='20' y='24' width='68' height='84' rx='9' fill='#6B4C8A'/><rect x='27' y='24' width='61' height='84' rx='7' fill='#fff'/><rect x='38' y='42' width='40' height='5' rx='2.5' fill='#E6D3EE'/><rect x='38' y='56' width='34' height='5' rx='2.5' fill='#EFE6F5'/><rect x='38' y='70' width='40' height='5' rx='2.5' fill='#EFE6F5'/><circle cx='47' cy='90' r='7' fill='#2E8B6A'/><path d='M43 90l3 3 6-7' stroke='#fff' stroke-width='2.5' fill='none' stroke-linecap='round'/><g class='p'><path d='M86 38l16-18 7 7-18 16-9 3z' fill='#B5306A'/></g><path class='s' d='M104 76l3 8 8 3-8 3-3 8-3-8-8-3 8-3z' fill='#E0A030'/></svg>"""


def _ico(inner):
    return "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'>" + inner + "</svg>"


ICONS = {
    "diagnose": _ico("<circle cx='24' cy='24' r='19' fill='#F9E3EC'/><circle cx='24' cy='24' r='11' fill='none' stroke='#B5306A' stroke-width='3'/><circle cx='24' cy='24' r='4' fill='#B5306A'><animate attributeName='r' values='3;5.5;3' dur='2s' repeatCount='indefinite'/></circle>"),
    "tutor": _ico("<rect x='5' y='8' width='32' height='23' rx='10' fill='#EFE6F5'/><path d='M13 31l-2 9 11-9z' fill='#EFE6F5'/><circle cx='15' cy='20' r='2.6' fill='#6B4C8A'><animate attributeName='opacity' values='1;.2;1' dur='1.4s' repeatCount='indefinite'/></circle><circle cx='21' cy='20' r='2.6' fill='#6B4C8A'><animate attributeName='opacity' values='1;.2;1' dur='1.4s' begin='.25s' repeatCount='indefinite'/></circle><circle cx='27' cy='20' r='2.6' fill='#6B4C8A'><animate attributeName='opacity' values='1;.2;1' dur='1.4s' begin='.5s' repeatCount='indefinite'/></circle><circle cx='38' cy='36' r='7' fill='#B5306A'/>"),
    "check": _ico("<rect x='9' y='5' width='30' height='38' rx='6' fill='#E3F0EA'/><path d='M15 16l3 3 6-7M15 27l3 3 6-7' stroke='#2E8B6A' stroke-width='3' fill='none' stroke-linecap='round'/><rect x='28' y='16' width='6' height='3' rx='1.5' fill='#9CC9B6'/><rect x='28' y='27' width='6' height='3' rx='1.5' fill='#9CC9B6'/>"),
    "teachback": _ico("<path d='M9 39l2-10 21-21 8 8-21 21z' fill='#F9E3EC' stroke='#B5306A' stroke-width='2.6' stroke-linejoin='round'><animateTransform attributeName='transform' type='rotate' values='0 24 24;-4 24 24;0 24 24' dur='2.4s' repeatCount='indefinite'/></path>"),
    "review": _ico("<g><animateTransform attributeName='transform' type='rotate' from='0 24 24' to='360 24 24' dur='9s' repeatCount='indefinite'/><path d='M10 22a14 14 0 0 1 25-8' fill='none' stroke='#6B4C8A' stroke-width='3.4' stroke-linecap='round'/><path d='M38 26a14 14 0 0 1-25 8' fill='none' stroke='#B5306A' stroke-width='3.4' stroke-linecap='round'/><path d='M36 6v9h-9M12 42v-9h9' fill='none' stroke='#6B4C8A' stroke-width='3.4' stroke-linecap='round' stroke-linejoin='round'/></g>"),
    "photo": _ico("<rect x='5' y='10' width='38' height='28' rx='6' fill='#EFE6F5'/><circle cx='16' cy='20' r='4' fill='#B5306A'><animate attributeName='opacity' values='1;.4;1' dur='2.4s' repeatCount='indefinite'/></circle><path d='M7 35l11-11 8 8 6-6 9 9' fill='none' stroke='#6B4C8A' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/>"),
    "report": _ico("<rect x='7' y='27' width='9' height='15' rx='2.5' fill='#CDB8E4'/><rect x='19' y='18' width='9' height='24' rx='2.5' fill='#6B4C8A'/><rect x='31' y='8' width='9' height='34' rx='2.5' fill='#B5306A'><animate attributeName='opacity' values='1;.65;1' dur='2.6s' repeatCount='indefinite'/></rect>"),
    "spark": _ico("<path d='M24 5l5 14 14 5-14 5-5 14-5-14-14-5 14-5z' fill='#B5306A'><animateTransform attributeName='transform' type='rotate' from='0 24 24' to='360 24 24' dur='12s' repeatCount='indefinite'/></path><circle cx='38' cy='10' r='3' fill='#E0A030'/>"),
}


# ------------------------------------------------------------------ components
GLYPH = {"success": "✓", "error": "×", "warn": "!", "info": "i", "lock": "!"}


def note(kind, title, body="", raw=False):
    b = body if raw else esc(body)
    st.markdown(H(f"<div class='note {kind}'><div class='ic'>{GLYPH[kind]}</div><div><b>{esc(title)}</b>" + (f"<p>{b}</p>" if b else "") + "</div></div>"),
                unsafe_allow_html=True)


def flash(kind, title, body=""):
    st.session_state["_flash"] = (kind, title, body)


def show_flash():
    f = st.session_state.pop("_flash", None)
    if f:
        note(*f)


def process_photo(raw):
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
    out = io.BytesIO()
    ImageOps.fit(im, (256, 256)).save(out, "JPEG", quality=85)
    return out.getvalue()


def avatar(u, size=46):
    p = db.photo(u["id"])
    if p:
        return f"<img class='avatar' style='width:{size}px;height:{size}px' src='data:image/jpeg;base64,{base64.b64encode(p).decode()}'/>"
    ini = "".join(w[0] for w in (u.get("name") or "?").split()[:2]).upper() or "?"
    return f"<span class='avatar' style='width:{size}px;height:{size}px;font-size:{int(size * .38)}px'>{esc(ini)}</span>"


def completeness(u):
    fields = ["name", "username", "email", "dob", "mobile", "address", "bio", "institution", "interests"]
    done = sum(bool(u.get(f)) for f in fields) + bool(db.photo(u["id"])) + (u.get("education") not in (None, "", "Not specified"))
    return round(100 * done / (len(fields) + 2))