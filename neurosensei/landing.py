"""Public landing page: sticky navbar with anchors, animated hero, sections, FAQ."""
import streamlit as st
import ui
from catalog import LANG_RULES
from ui import H, svg_img

S = st.session_state
N_LANG = len(LANG_RULES)

FEATURES = [
    ("diagnose", "Find the exact gap", "A short diagnosis splits any topic into core concepts and shows which one you are really stuck on."),
    ("tutor", "A tutor that asks back", "Instead of dumping answers, it explains one idea at a time and asks you to reason, like a patient personal tutor."),
    ("check", "Proof, not guesses", "Checks use brand-new questions you have never seen, with no hints, so a pass means real understanding."),
    ("teachback", "Teach it back", "Explain a concept in your own words. The AI marks what you got right and what you missed."),
    ("review", "Never forget it", "Every missed question comes back on a 1, 3, 7, 14 and 30 day schedule until it sticks."),
    ("photo", "Snap your notes", "Attach a photo of messy handwriting, a PDF or a text file. It becomes clean, readable notes you can ask questions about."),
    ("report", "Reports that show growth", "Before, after and retained scores, charts over time, weak spots and downloadable reports."),
    ("spark", "Ask anything, anytime", f"A calm study chat answers quick questions in {N_LANG} languages, at your level."),
]
FAQ = [
    ("Is NeuroSensei free?", "This prototype is free to try. You only need an account to save your progress."),
    ("Which languages does the tutor speak?", f"{N_LANG} languages: English, Hindi, Hinglish, Tamil, Telugu, Bengali, Marathi and Gujarati. You can switch any time and even type your language in English letters."),
    ("How do you prove that I learned something?", "You answer a diagnostic first. After learning, you face new questions you have never seen. A day later you are tested again. The report compares all three."),
    ("Can I upload handwritten notes?", "Yes. Use the paperclip in the study chat to attach a photo, PDF or text file, and the AI turns it into clean notes and explains it."),
    ("Who can see my data?", "Your chats and learning data are visible only to you. Administrators can see your profile details and simple usage counts, never your conversations or answers."),
    ("I forgot my password. What now?", "Use Forgot password on the sign-in page. Confirm your username or email, your email and your date of birth to set a new password."),
]


def _go(tab):
    S.site = "auth"
    S.auth_tab = tab
    S.pop("reset_mode", None)
    st.rerun()


def _sec(id_, eyebrow, title, lead=""):
    return (f"<div class='sec reveal' id='{id_}'><span class='eyebrow'>{eyebrow}</span><h2>{title}</h2>"
            + (f"<p class='lead'>{lead}</p>" if lead else "") + "</div>")


def screen():
    ui.inject(sidebar=False)
    with st.container(key="topnav"):
        c1, c2, c3, c4 = st.columns([1.5, 4.2, 0.9, 1.0], vertical_alignment="center")
        c1.markdown(ui.LOGO, unsafe_allow_html=True)
        c2.markdown(H("""<div class='navlinks'><a href='#features'>Features</a><a href='#how'>How it works</a>
            <a href='#languages'>Languages</a><a href='#proof'>Proof</a><a href='#who'>Who it's for</a><a href='#faq'>FAQ</a></div>"""),
                    unsafe_allow_html=True)
        if c3.button("Log in", key="nav_login"):
            _go("Sign in")
        if c4.button("Sign up", key="nav_signup", type="primary"):
            _go("Create account")

    L, R = st.columns([1.05, 1], gap="large", vertical_alignment="center")
    with L:
        st.markdown(H("""<div class='hero2 reveal'><span class='chip'>AI tutor · English · हिन्दी · தமிழ் · বাংলা · +4 more</span>
            <h1>Reach the summit of <span class='grad'>any subject.</span></h1>
            <p class='lead'>NeuroSensei finds exactly where you are stuck, teaches it your way, and then proves you have learned it, on questions you have never seen.</p></div>"""),
                    unsafe_allow_html=True)
        b1, b2, _ = st.columns([1, 1, 0.8])
        if b1.button("Start free", key="hero_start", type="primary"):
            _go("Create account")
        if b2.button("I have an account", key="hero_login"):
            _go("Sign in")
        st.markdown("<a class='ghost' href='#how'>See how it works ↓</a>", unsafe_allow_html=True)
    with R:
        st.markdown(f"<div class='heroart'>{svg_img(ui.HERO_SVG, '', 'A learner climbing a mountain toward mastery')}</div>", unsafe_allow_html=True)

    st.markdown(H("""<div class='strip'><div><b>4 steps</b><span>diagnose, learn, check, retest</span></div>
        <div><b>8 languages</b><span>English, Hindi, Tamil, Bengali &amp; more</span></div><div><b>24 hours</b><span>until your retention retest</span></div>
        <div><b>Photo + PDF</b><span>notes made readable by AI</span></div></div>"""), unsafe_allow_html=True)

    cards = "".join(
        f"<div class='fcard reveal' style='animation-delay:{(i % 4) * .08}s'>{svg_img(ui.ICONS[k], 'ico')}<b>{t}</b><span>{d}</span></div>"
        for i, (k, t, d) in enumerate(FEATURES))
    st.markdown(_sec("features", "Features", "Everything a personal tutor does, and a way to prove it worked",
                     "Most learning apps measure how long you stayed. NeuroSensei measures what you actually learned.")
                + f"<div class='grid'>{cards}</div>", unsafe_allow_html=True)

    steps = [("1", "Diagnose", "Answer a few questions so the AI knows where you really stand."),
             ("2", "Learn", "Chat with a Socratic tutor that fixes the exact misconception."),
             ("3", "Check", "Face fresh questions with no hints. Pass to mark the concept mastered."),
             ("4", "Retest", "A day later you are tested again to prove it stuck.")]
    st.markdown(_sec("how", "How it works", "A simple loop that turns effort into proof")
                + "<div class='steps'>" + "".join(
                    f"<div class='step' style='animation-delay:{i * .15}s'><div class='n'>{n}</div><b>{t}</b><span>{d}</span></div>"
                    for i, (n, t, d) in enumerate(steps)) + "</div>", unsafe_allow_html=True)

    st.markdown(_sec("languages", "Languages", "Learn in the language you think in",
                     "The tutor explains in 8 languages and understands your language typed in English letters.")
                + H("""<div class='bubble'><em>ENGLISH</em>Plants make food using sunlight. What else do you think a leaf needs besides light?</div>
                <div class='bubble' style='animation-delay:.15s'><em>हिन्दी</em>पौधे सूरज की रोशनी से अपना भोजन बनाते हैं। तुम्हें क्या लगता है, पत्ती को रोशनी के अलावा और क्या चाहिए?</div>
                <div class='bubble' style='animation-delay:.3s'><em>தமிழ்</em>தாவரங்கள் சூரிய ஒளியைப் பயன்படுத்தி உணவு தயாரிக்கின்றன. ஒளியைத் தவிர ஒரு இலைக்கு வேறு என்ன தேவை என்று நினைக்கிறீர்கள்?</div>
                <div class='bubble' style='animation-delay:.45s'><em>বাংলা</em>গাছপালা সূর্যের আলো ব্যবহার করে খাবার তৈরি করে। আলো ছাড়া একটি পাতার আর কী দরকার বলে তোমার মনে হয়?</div>
                <div class='bubble' style='animation-delay:.6s'><em>HINGLISH</em>Plants sunlight se apna khana banate hain. Tumhe kya lagta hai, leaf ko light ke alawa aur kya chahiye?</div>
                <p class='small' style='text-align:center'>Also in తెలుగు · मराठी · ગુજરાતી</p>"""),
                unsafe_allow_html=True)

    rows = [("Before", 25, "#A9BDE5"), ("After", 100, "#4966C5"), ("24h retest", 100, "#24A078")]
    bars = "".join(f"<div class='prow'><span>{n}</span><div class='bar'><i style='width:{v}%;background:{c}'></i></div><em>{v}%</em></div>" for n, v, c in rows)
    st.markdown(_sec("proof", "Proof", "See the difference in numbers", "Every concept gets a before, an after and a retest. That is the proof.")
                + f"<div class='proof reveal' style='max-width:640px;margin-top:22px'><div class='ph'><b>Photosynthesis · Light reactions</b><span class='chip alt'>Sample data</span></div>{bars}</div>",
                unsafe_allow_html=True)

    who = [("School students", "Understand the chapter, not just memorise it, and revise with spaced review."),
           ("Exam aspirants", "Find weak concepts fast, practise on fresh questions and track real progress."),
           ("Self-learners", "Turn any topic or your own notes into a guided path with clear proof of progress.")]
    st.markdown(_sec("who", "Who it's for", "Built for people who want to actually learn")
                + "<div class='grid'>" + "".join(f"<div class='usecard reveal'><b>{t}</b><span>{d}</span></div>" for t, d in who) + "</div>",
                unsafe_allow_html=True)

    st.markdown(_sec("faq", "FAQ", "Questions, answered")
                + "".join(f"<details class='faq'><summary>{q}</summary><p>{a}</p></details>" for q, a in FAQ), unsafe_allow_html=True)

    with st.container(key="ctabox"):
        st.markdown("<h2>Ready to climb?</h2><p>Create a free account and prove what you know.</p>", unsafe_allow_html=True)
        _, m, _ = st.columns([1, 1, 1])
        if m.button("Create my account", key="cta_signup", type="primary", use_container_width=True):
            _go("Create account")
    st.markdown(H(f"<div class='foot'>{ui.LOGO}<span>© 2026 NeuroSensei · An AI tutor that proves learning</span></div>"), unsafe_allow_html=True)