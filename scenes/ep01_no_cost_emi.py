from __future__ import annotations

from pathlib import Path

from manim import *

# ---------------------------------------------------------------------------
# Color Palette (Clean Modern Fintech Dark Theme)
# ---------------------------------------------------------------------------
BG = "#0B1020"
CARD = "#141B2D"
BORDER = "#26324E"
TEXT_MAIN = "#F8FAFC"
TEXT_MUTED = "#94A3B8"
ACCENT_BLUE = "#38BDF8"
ACCENT_GREEN = "#10B981"
ACCENT_RED = "#EF4444"
ACCENT_AMBER = "#F59E0B"

FONT_EN = "Inter"
FONT_HI = "Noto Sans Devanagari"

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
ICONS_DIR = ASSETS_DIR / "icons"


def load_icon(filename: str, height: float = 0.55, color: str = ACCENT_BLUE) -> Mobject:
    """Load a Lucide stroke-based SVG icon from assets/icons safely."""
    path = ICONS_DIR / filename
    if path.is_file():
        icon = SVGMobject(str(path))
        icon.set_fill(opacity=0)
        icon.set_stroke(color=color, width=2.8)
        icon.height = height
        return icon
    return Circle(radius=height / 2, color=color, stroke_width=2.8)


def txt_en(s: str, size: int = 28, color: str = TEXT_MAIN, weight=NORMAL) -> Text:
    return Text(s, font=FONT_EN, font_size=size, color=color, weight=weight)


def txt_hi(s: str, size: int = 26, color: str = TEXT_MAIN, weight=NORMAL) -> Text:
    return Text(s, font=FONT_HI, font_size=size, color=color, weight=weight)


def card(width: float, height: float, stroke: str = BORDER, fill: str = CARD) -> RoundedRectangle:
    return RoundedRectangle(
        corner_radius=0.22,
        width=width,
        height=height,
        fill_color=fill,
        fill_opacity=1.0,
        stroke_color=stroke,
        stroke_width=2.0,
    )


class NoCostEMIScene(Scene):
    """Ep 01 — No-Cost EMI Math: 0% Interest ka Asli Hisaab.

    Synced precisely to Whisper timestamps (95.30s total, zero on-screen captions).
    """

    def sync_to(self, target_time: float) -> None:
        """Wait until scene clock reaches target_time (seconds)."""
        dt = target_time - self.renderer.time
        if dt > 0.02:
            self.wait(dt)

    def construct(self) -> None:
        self.camera.background_color = BG

        # Subtle background top accent line
        top_bar = Line(LEFT * 6.4, RIGHT * 6.4, color=BORDER, stroke_width=1.5).to_edge(UP, buff=0.45)
        self.add(top_bar)

        # Small hypothetical example badge (DATA_RULE.md: labeled as example)
        badge_bg = RoundedRectangle(
            corner_radius=0.14, width=3.1, height=0.42,
            fill_color="#1A243B", fill_opacity=0.95, stroke_color=BORDER, stroke_width=1.2,
        ).to_corner(UR, buff=0.55)
        badge_txt = txt_hi("मान लीजिए · Example", size=16, color=TEXT_MUTED).move_to(badge_bg)
        badge = VGroup(badge_bg, badge_txt)

        # ===================================================================
        # SCENE 1: HOOK (0.00 - 16.91s)
        # ===================================================================
        hero_card = card(8.8, 3.2, stroke=ACCENT_BLUE).shift(UP * 0.2)
        tag_icon = load_icon("tag.svg", height=0.65, color=ACCENT_BLUE)
        hero_title = txt_en("NO-COST EMI", size=54, color=TEXT_MAIN, weight=BOLD)
        hero_sub = txt_en("0% INTEREST", size=34, color=ACCENT_GREEN, weight=BOLD)
        hero_row = VGroup(tag_icon, hero_title).arrange(RIGHT, buff=0.35)
        hero_stack = VGroup(hero_row, hero_sub).arrange(DOWN, buff=0.32).move_to(hero_card)

        self.play(FadeIn(hero_card, scale=0.96), FadeIn(tag_icon), Write(hero_title), run_time=1.3)
        self.sync_to(4.2)
        self.play(FadeIn(hero_sub, shift=UP * 0.2), run_time=0.8)

        # Visual question mark stamp at 10.55s ("लेकिन क्या सच में कोई extra पैसा नहीं लगता?")
        self.sync_to(10.55)
        q_bg = Circle(radius=0.58, fill_color=ACCENT_RED, fill_opacity=0.95, stroke_color=TEXT_MAIN, stroke_width=2.5)
        q_mark = txt_en("?", size=50, color=TEXT_MAIN, weight=BOLD).move_to(q_bg)
        q_badge = VGroup(q_bg, q_mark).move_to(hero_card.get_corner(UR) + LEFT * 0.25 + DOWN * 0.15)
        self.play(
            hero_card.animate.set_stroke(color=ACCENT_RED, width=2.5),
            hero_sub.animate.set_color(ACCENT_AMBER),
            FadeIn(q_badge, scale=0.6),
            run_time=0.9,
        )
        free_line = Line(hero_sub.get_left() + LEFT * 0.1, hero_sub.get_right() + RIGHT * 0.1, color=ACCENT_RED, stroke_width=5)
        self.play(Create(free_line), run_time=0.6)

        self.sync_to(16.1)
        self.play(FadeOut(VGroup(hero_card, hero_stack, q_badge, free_line)), run_time=0.7)

        # ===================================================================
        # SCENE 2: LAPTOP SETUP & UPFRONT DISCOUNT (16.91 - 42.15s)
        # ===================================================================
        self.sync_to(16.91)
        self.play(FadeIn(badge), run_time=0.4)

        sec_label_1 = txt_hi("उदाहरण · सीधा भुगतान", size=24, color=ACCENT_BLUE, weight=BOLD).to_corner(UL, buff=0.55)
        self.play(FadeIn(sec_label_1, shift=RIGHT * 0.2), run_time=0.5)

        laptop_card = card(4.2, 3.6, stroke=ACCENT_BLUE).shift(LEFT * 3.4 + DOWN * 0.2)
        lap_icon = load_icon("laptop.svg", height=1.25, color=ACCENT_BLUE)
        lap_name = txt_hi("लैपटॉप", size=26, color=TEXT_MUTED)
        lap_price = txt_en("₹60,000", size=42, color=TEXT_MAIN, weight=BOLD)
        VGroup(lap_icon, lap_name, lap_price).arrange(DOWN, buff=0.28).move_to(laptop_card)

        self.play(FadeIn(laptop_card, scale=0.95), FadeIn(lap_icon), FadeIn(lap_name), Write(lap_price), run_time=1.4)

        # Hold calmly during 19–33s while TTS finishes intro sentence
        self.sync_to(33.15)

        # Right side: 10% instant discount breakdown
        calc_card = card(5.4, 3.6, stroke=ACCENT_GREEN).shift(RIGHT * 2.5 + DOWN * 0.2)
        disc_icon = load_icon("percent.svg", height=0.52, color=ACCENT_GREEN)
        disc_title = txt_en("10% Instant Discount", size=26, color=ACCENT_GREEN, weight=BOLD)
        disc_row = VGroup(disc_icon, disc_title).arrange(RIGHT, buff=0.2)

        disc_amt = txt_en("− ₹6,000", size=40, color=ACCENT_GREEN, weight=BOLD)
        divider = Line(LEFT * 2.1, RIGHT * 2.1, color=BORDER, stroke_width=2)
        net_label = txt_hi("सीधी कीमत", size=22, color=TEXT_MUTED)
        net_val = txt_en("₹54,000", size=48, color=TEXT_MAIN, weight=BOLD)
        net_group = VGroup(net_label, net_val).arrange(DOWN, buff=0.1)

        right_content = VGroup(disc_row, disc_amt, divider, net_group).arrange(DOWN, buff=0.28).move_to(calc_card)

        self.play(FadeIn(calc_card, shift=LEFT * 0.3), FadeIn(disc_row), Write(disc_amt), run_time=1.2)
        self.sync_to(38.0)
        self.play(Create(divider), FadeIn(net_group, scale=0.9), run_time=1.0)

        self.sync_to(41.4)
        self.play(FadeOut(VGroup(sec_label_1, laptop_card, lap_icon, lap_name, lap_price, calc_card, right_content)), run_time=0.7)

        # ===================================================================
        # SCENE 3: HIDDEN COST BREAKDOWN + BAR COMPARISON (42.15 - 79.69s)
        # ===================================================================
        self.sync_to(42.15)
        sec_label_2 = txt_hi("6 महीने · No-Cost EMI का गणित", size=24, color=ACCENT_RED, weight=BOLD).to_corner(UL, buff=0.55)
        self.play(FadeIn(sec_label_2, shift=RIGHT * 0.2), run_time=0.5)

        # Left panel: step-by-step cost stack
        emi_card = card(5.4, 5.1, stroke=BORDER).shift(LEFT * 3.3 + DOWN * 0.35)
        cc_icon = load_icon("credit-card.svg", height=0.48, color=ACCENT_AMBER)
        emi_head = VGroup(cc_icon, txt_en("6-Month EMI Plan", size=25, color=TEXT_MAIN, weight=BOLD)).arrange(RIGHT, buff=0.2)
        emi_head.move_to(emi_card.get_top() + DOWN * 0.55)
        self.play(FadeIn(emi_card), FadeIn(emi_head), run_time=0.8)

        def cost_row(label_text: str, amount_text: str, amt_color: str, y_pos: float, is_hi: bool = False) -> VGroup:
            lbl = txt_hi(label_text, size=20, color=TEXT_MUTED) if is_hi else txt_en(label_text, size=20, color=TEXT_MUTED)
            amt = txt_en(amount_text, size=24, color=amt_color, weight=BOLD)
            lbl.move_to(LEFT * 5.65 + UP * y_pos, aligned_edge=LEFT)
            amt.move_to(LEFT * 0.95 + UP * y_pos, aligned_edge=RIGHT)
            return VGroup(lbl, amt)

        # 46.0s: Discount lost → full ₹60,000
        self.sync_to(46.0)
        row_base = cost_row("Base (No Discount)", "₹60,000", TEXT_MAIN, 1.05)
        self.play(FadeIn(row_base, shift=RIGHT * 0.2), run_time=0.7)

        # 52.17s: Processing fee ₹500
        self.sync_to(52.17)
        row_fee = cost_row("+ Processing Fee", "₹500", ACCENT_AMBER, 0.32)
        self.play(FadeIn(row_fee, shift=RIGHT * 0.2), run_time=0.7)

        # 56.5s: 18% GST on fee ₹90
        self.sync_to(56.5)
        row_gst = cost_row("+ 18% GST on Fee", "₹90", ACCENT_RED, -0.40)
        self.play(FadeIn(row_gst, shift=RIGHT * 0.2), run_time=0.7)

        # 61.67s: Note on monthly GST on bank interest
        self.sync_to(61.67)
        note_icon = load_icon("landmark.svg", height=0.38, color=ACCENT_AMBER)
        note_txt = txt_hi("+ Bank interest पर भी GST", size=17, color=ACCENT_AMBER)
        row_note = VGroup(note_icon, note_txt).arrange(RIGHT, buff=0.18).move_to(LEFT * 3.3 + DOWN * 1.15)
        self.play(FadeIn(row_note), run_time=0.7)

        # 66.59s: Total ₹60,590
        self.sync_to(66.59)
        tot_line = Line(LEFT * 5.65 + DOWN * 1.65, LEFT * 0.95 + DOWN * 1.65, color=ACCENT_RED, stroke_width=2.5)
        row_total = VGroup(
            txt_en("Total Paid", size=22, color=TEXT_MAIN, weight=BOLD).move_to(LEFT * 5.65 + DOWN * 2.15, aligned_edge=LEFT),
            txt_en("₹60,590", size=34, color=ACCENT_RED, weight=BOLD).move_to(LEFT * 0.95 + DOWN * 2.15, aligned_edge=RIGHT),
        )
        self.play(Create(tot_line), FadeIn(row_total, scale=0.92), emi_card.animate.set_stroke(color=ACCENT_RED), run_time=1.0)

        # Right panel: Visual Bar Comparison (₹54,000 vs ₹60,590)
        self.sync_to(70.0)
        chart_axes = Axes(
            x_range=[0, 3, 1],
            y_range=[0, 70000, 20000],
            x_length=4.6,
            y_length=4.0,
            axis_config={"color": BORDER, "stroke_width": 2, "include_tip": False},
            y_axis_config={"include_numbers": False},
        ).shift(RIGHT * 3.35 + DOWN * 0.35)

        bar_upfront = Rectangle(
            width=1.15,
            height=chart_axes.c2p(0, 54000)[1] - chart_axes.c2p(0, 0)[1],
            fill_color=ACCENT_GREEN, fill_opacity=0.88, stroke_width=0,
        ).move_to(chart_axes.c2p(0.95, 0), aligned_edge=DOWN)

        bar_emi_base = Rectangle(
            width=1.15,
            height=chart_axes.c2p(0, 54000)[1] - chart_axes.c2p(0, 0)[1],
            fill_color="#3B82F6", fill_opacity=0.72, stroke_width=0,
        ).move_to(chart_axes.c2p(2.15, 0), aligned_edge=DOWN)

        bar_emi_extra = Rectangle(
            width=1.15,
            height=chart_axes.c2p(0, 6590)[1] - chart_axes.c2p(0, 0)[1],
            fill_color=ACCENT_RED, fill_opacity=0.95, stroke_color=TEXT_MAIN, stroke_width=1.5,
        ).next_to(bar_emi_base, UP, buff=0)

        lbl_u_top = txt_en("₹54,000", size=20, color=ACCENT_GREEN, weight=BOLD).next_to(bar_upfront, UP, buff=0.12)
        lbl_u_bot = txt_hi("सीधा Cash", size=18, color=TEXT_MUTED).next_to(bar_upfront, DOWN, buff=0.18)
        lbl_e_top = txt_en("₹60,590", size=20, color=ACCENT_RED, weight=BOLD).next_to(bar_emi_extra, UP, buff=0.12)
        lbl_e_bot = txt_en("No-Cost EMI", size=18, color=TEXT_MUTED).next_to(bar_emi_base, DOWN, buff=0.18)

        self.play(Create(chart_axes.x_axis), Create(chart_axes.y_axis), run_time=0.6)
        self.play(GrowFromEdge(bar_upfront, DOWN), FadeIn(lbl_u_top), FadeIn(lbl_u_bot), run_time=0.9)
        self.play(GrowFromEdge(bar_emi_base, DOWN), run_time=0.7)
        self.play(GrowFromEdge(bar_emi_extra, DOWN), FadeIn(lbl_e_top), FadeIn(lbl_e_bot), run_time=0.8)

        # 74.59s: Callout "+₹6,590 Extra"
        self.sync_to(74.59)
        extra_pill_bg = RoundedRectangle(
            corner_radius=0.16, width=2.85, height=0.65,
            fill_color=ACCENT_RED, fill_opacity=0.96, stroke_color=TEXT_MAIN, stroke_width=2,
        ).move_to(RIGHT * 3.35 + UP * 2.15)
        extra_pill_txt = txt_en("+ ₹6,590 EXTRA", size=23, color=TEXT_MAIN, weight=BOLD).move_to(extra_pill_bg)
        extra_pill = VGroup(extra_pill_bg, extra_pill_txt)
        self.play(FadeIn(extra_pill, scale=0.75), run_time=0.7)

        self.sync_to(79.0)
        self.play(
            FadeOut(VGroup(
                sec_label_2, emi_card, emi_head, row_base, row_fee, row_gst, row_note,
                tot_line, row_total, chart_axes, bar_upfront, bar_emi_base, bar_emi_extra,
                lbl_u_top, lbl_u_bot, lbl_e_top, lbl_e_bot, extra_pill,
            )),
            run_time=0.7,
        )

        # ===================================================================
        # SCENE 4: 3-POINT CHECKLIST TAKEAWAY (79.69 - 95.30s)
        # ===================================================================
        self.sync_to(79.69)
        final_head = txt_hi("ऑफर से पहले ये 3 चीज़ें चेक करें", size=34, color=TEXT_MAIN, weight=BOLD).shift(UP * 2.15)
        self.play(FadeIn(final_head, shift=DOWN * 0.2), run_time=0.8)

        def check_card(idx_num: str, icon_name: str, label_hi: str, sub_en: str, x_pos: float, color: str) -> VGroup:
            box = card(3.7, 3.1, stroke=color).shift(RIGHT * x_pos + DOWN * 0.45)
            ic = load_icon(icon_name, height=0.68, color=color)
            num = txt_en(idx_num, size=22, color=color, weight=BOLD)
            lbl = txt_hi(label_hi, size=23, color=TEXT_MAIN, weight=BOLD)
            sub = txt_en(sub_en, size=18, color=TEXT_MUTED)
            content = VGroup(num, ic, lbl, sub).arrange(DOWN, buff=0.22).move_to(box)
            return VGroup(box, content)

        c1 = check_card("01", "percent.svg", "Cash Discount", "कितना छूट रहा है?", -4.15, ACCENT_GREEN)
        c2 = check_card("02", "calculator.svg", "Processing Fee", "एकमुश्त चार्ज", 0.0, ACCENT_AMBER)
        c3 = check_card("03", "shield-check.svg", "Total + GST", "असली कुल कीमत", 4.15, ACCENT_BLUE)

        self.sync_to(87.65)
        self.play(FadeIn(c1, shift=UP * 0.25), run_time=0.65)
        self.sync_to(89.2)
        self.play(FadeIn(c2, shift=UP * 0.25), run_time=0.65)
        self.sync_to(90.77)
        self.play(FadeIn(c3, shift=UP * 0.25), run_time=0.65)

        self.sync_to(93.0)
        foot_ok = VGroup(
            load_icon("circle-check.svg", height=0.4, color=ACCENT_GREEN),
            txt_hi("हमेशा असली कुल कीमत compare करें", size=21, color=ACCENT_GREEN, weight=BOLD),
        ).arrange(RIGHT, buff=0.2).shift(DOWN * 2.65)
        self.play(FadeIn(foot_ok, shift=UP * 0.15), run_time=0.6)

        # Finish at exact voiceover end (95.30s)
        self.sync_to(95.30)
