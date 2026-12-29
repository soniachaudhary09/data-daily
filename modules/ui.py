"""The look of Data Daily: colours, cards, badges and tables."""
from html import escape

import streamlit as st

INDIGO, PURPLE, TEAL, CORAL, YELLOW = "#5546E8", "#A855F7", "#18C6B3", "#FF8066", "#FFC857"
SKY = "#82AAFF"
TOOL_COLOUR = {"SQL": INDIGO, "Excel": TEAL, "Power BI": CORAL, "Python": YELLOW, "Networking": SKY, "Interview": PURPLE}
TOOL_ICON = {"SQL": "database", "Excel": "table_chart", "Power BI": "monitoring", "Python": "code", "Networking": "lan", "Interview": "forum"}
LEVEL_COLOUR = {"Easy": TEAL, "Medium": YELLOW, "Hard": CORAL}

CHART = "#7C6BFF"  # a slightly lighter indigo, clear on both light and dark cards


def both(light, dark):
    """The browser picks the right colour by itself when you change between light and dark mode."""
    return f"light-dark({light}, {dark})"


COLOURS = {
    "card": both("#FFFFFF", "#30264C"), "text": both("#29234A", "#F4F3FF"), "soft": both("#676380", "#BDB6D6"),
    "border": both("#E8E4F2", "#483C6B"), "track": both("#ECE9F8", "#453A66"),
    "shadow": "0 4px 18px " + both("rgba(41,35,74,.07)", "transparent"),
}


def html(code):
    st.markdown(" ".join(code.split("\n")), unsafe_allow_html=True)


def apply_style():
    c = COLOURS
    buttons = "".join(
        f".st-key-start-{tool.replace(' ', '-')} button {{ background:{colour}; border-color:{colour}; "
        f"color:{'#FFFFFF' if colour == INDIGO else '#29234A'}; }}"
        f".st-key-tool-{tool.replace(' ', '-')} {{ border-top:5px solid {colour} !important; }}"
        for tool, colour in TOOL_COLOUR.items())
    html(f"""<style>
    .stMainBlockContainer {{ max-width:1240px; padding-top:3.2rem; }}
    [class*="st-key-card"], [class*="st-key-tool-"] {{ background:{c['card']}; border:1px solid {c['border']} !important;
      border-radius:18px !important; box-shadow:{c['shadow']}; padding:1.1rem 1.2rem; }}
    [class*="st-key-tool-"] {{ transition:transform .18s ease; }}
    [class*="st-key-tool-"]:hover {{ transform:translateY(-3px); }}
    .stButton button {{ font-weight:600; transition:filter .15s ease; }}
    .stButton button:hover {{ filter:brightness(1.06); }}
    button[kind="primary"], button[data-testid="stBaseButton-primary"] {{ background:{INDIGO}; border-color:{INDIGO}; color:#FFFFFF; }}
    {buttons}
    .dd-hero {{ background:linear-gradient(120deg,#4A3BD6,#7C3AED); color:#FFFFFF; border-radius:22px; padding:1.7rem 1.9rem; }}
    .dd-hero b {{ display:block; font-size:1.75rem; line-height:1.25; }}
    .dd-hero span {{ display:block; font-size:1.08rem; margin-top:.35rem; }}
    .dd-hero small {{ display:block; font-size:.92rem; margin-top:.6rem; opacity:.94; max-width:44rem; }}
    .dd-stats {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:14px; }}
    .dd-stat {{ background:{c['card']}; border:1px solid {c['border']}; border-radius:18px; padding:1rem 1.15rem; box-shadow:{c['shadow']}; }}
    .dd-stat strong {{ display:block; font-size:1.9rem; line-height:1.2; color:{c['text']}; }}
    .dd-stat span {{ font-size:.88rem; font-weight:600; color:{c['text']}; }}
    .dd-stat small {{ display:block; color:{c['soft']}; font-size:.8rem; }}
    .dd-icon {{ font-family:"Material Symbols Rounded"; font-size:22px; line-height:1; width:40px; height:40px; border-radius:12px;
      display:inline-flex; align-items:center; justify-content:center; color:#29234A; margin-bottom:.5rem; font-feature-settings:"liga"; }}
    .dd-bar {{ height:9px; border-radius:9px; background:{c['track']}; overflow:hidden; margin:.35rem 0 .3rem; }}
    .dd-bar i {{ display:block; height:100%; border-radius:9px; }}
    .dd-soft {{ color:{c['soft']}; font-size:.87rem; }}
    .dd-title {{ font-size:1.12rem; font-weight:700; color:{c['text']}; }}
    .dd-badge {{ display:inline-block; border-radius:99px; padding:.14rem .7rem; font-size:.78rem; font-weight:700; color:#29234A; margin:0 .35rem .3rem 0; }}
    .dd-plain {{ background:{c['track']}; color:{c['text']}; }}
    .dd-row {{ display:flex; gap:.7rem; align-items:flex-start; padding:.5rem 0; border-bottom:1px solid {c['border']}; color:{c['text']}; font-size:.92rem; }}
    .dd-row:last-child {{ border-bottom:0; }}
    .dd-dot {{ flex:none; width:11px; height:11px; border-radius:50%; margin-top:.36rem; }}
    .dd-table {{ overflow:auto; max-height:290px; border:1px solid {c['border']}; border-radius:12px; margin-bottom:1rem; }}
    .dd-table table {{ border-collapse:collapse; width:100%; font-size:.86rem; color:{c['text']}; background:{c['card']}; margin:0; }}
    .dd-table th {{ position:sticky; top:0; background:{c['track']}; text-align:left; padding:.42rem .75rem; border:0; color:{c['text']}; }}
    .dd-table td {{ padding:.38rem .75rem; border:0; border-top:1px solid {c['border']}; white-space:nowrap; }}
    .dd-note {{ border-radius:14px; padding:.85rem 1.05rem; color:{c['text']}; background:{c['card']}; border:1px solid {c['border']}; border-left:6px solid; }}
    .dd-level {{ display:flex; gap:1rem; align-items:center; }}
    .dd-games {{ background:linear-gradient(120deg,#6D28D9,#A21CAF); }}
    .dd-clock {{ font-size:1.5rem; font-weight:700; color:{c['text']}; }}
    .dd-hero, .dd-stats, .dd-level, .dd-note, .dd-bar.dd-gap {{ margin-bottom:1rem; }}
    </style>""")


def note(text, colour=INDIGO, title=""):
    heading = f"<b>{escape(title)}</b><br>" if title else ""
    html(f'<div class="dd-note" style="border-left-color:{colour}">{heading}{escape(text)}</div>')


def stat_cards(cards):
    """cards = list of (label, number, small text, icon, colour)"""
    boxes = "".join(
        f'<div class="dd-stat"><i class="dd-icon" style="background:{colour};font-style:normal;'
        f'{"color:#fff" if colour == INDIGO else ""}" aria-hidden="true">{icon}</i>'
        f'<strong>{escape(str(number))}</strong><span>{escape(label)}</span><small>{escape(small)}</small></div>'
        for label, number, small, icon, colour in cards)
    html(f'<div class="dd-stats">{boxes}</div>')


def bar(share, colour):
    return f'<div class="dd-bar"><i style="width:{min(max(share, 0), 1) * 100:.0f}%;background:{colour}"></i></div>'


def badges(question):
    html(f'<span class="dd-badge" style="background:{LEVEL_COLOUR.get(question["level"], YELLOW)}">{escape(question["level"])}</span>'
         f'<span class="dd-badge dd-plain">{escape(question["topic"])}</span>'
         f'<span class="dd-badge dd-plain">{escape(question["skill"])}</span>')


def show_table(table, tall=False):
    head = "".join(f"<th>{escape(str(c))}</th>" for c in table.columns)
    body = "".join("<tr>" + "".join(f"<td>{'NULL' if v is None else escape(str(v))}</td>" for v in row) + "</tr>"
                   for row in table.itertuples(index=False, name=None))
    html(f'<div class="dd-table" tabindex="0"{" style=max-height:none" if tall else ""}><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
    if table.empty:
        st.caption("The query worked, but no rows matched.")


def style_chart(chart, height):
    chart.update_layout(height=height, margin=dict(l=8, r=16, t=16, b=32), showlegend=False, bargap=.35, dragmode=False,
                        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    chart.update_xaxes(zeroline=False, title="", automargin=True)
    chart.update_yaxes(zeroline=False, title="", automargin=True)
    chart.update_traces(marker_cornerradius=6)
    st.plotly_chart(chart, width="stretch", config={"displayModeBar": False})


def level_card(points, level):
    number, name, start, following = level
    share = 1 if following is None else (points - start) / (following - start)
    text = "You reached the top level!" if following is None else f"{following - points} XP to the next level"
    html(f'<div class="dd-stat dd-level"><i class="dd-icon" style="font-style:normal;background:{YELLOW};margin:0" aria-hidden="true">trophy</i>'
         f'<div style="flex:1"><span>Level {number}: {escape(name)} · {points} XP</span>{bar(share, YELLOW)}<small>{text}</small></div></div>')
