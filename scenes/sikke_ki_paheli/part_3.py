from __future__ import annotations

from manim import *
from common import *


def _sec_09(scene: Scene) -> None:
    """The 1982 SAT Question (3:1 Ratio) [225.59s -> 264.45s]"""
    # 226.0s Header
    hdr = badge("SAT 1982 QUESTION", icon_name="calculator.svg", color=ACCENT_BLUE, height=0.6)
    hdr.to_edge(UP, buff=0.4)
    sync_to(scene, 226.0)
    scene.play(FadeIn(hdr, shift=DOWN * 0.3), run_time=0.8)

    # Geometry setup for 3x Circle and 1x Coin
    R = 1.5
    r = 0.5
    center_big = LEFT * 2.2 + DOWN * 0.3

    big_circle = Circle(
        radius=R,
        stroke_color=ACCENT_BLUE,
        stroke_width=3.5,
        fill_color=CARD,
        fill_opacity=0.4,
    )
    big_circle.move_to(center_big)
    big_label = txt_en("3x Radius", size=18, color=ACCENT_BLUE, weight=BOLD).move_to(center_big)

    start_pos = center_big + UP * (R + r)
    coin_init = make_coin(radius=r, color=ACCENT_AMBER, label="1x", arrow_color=ACCENT_RED)
    coin_init.move_to(start_pos)

    sync_to(scene, 230.0)
    scene.play(
        Create(big_circle),
        Write(big_label),
        FadeIn(coin_init, scale=0.8),
        run_time=1.2,
    )

    # Countdown badge at right
    cd_box = card(width=3.2, height=2.2, stroke=BORDER, fill=CARD)
    cd_box.move_to(RIGHT * 3.5 + UP * 1.0)
    cd_title = txt_hi("आपका जवाब?", size=22, color=TEXT_MUTED).move_to(cd_box.get_top() + DOWN * 0.35)
    cd_num = txt_en("3", size=54, color=ACCENT_AMBER, weight=BOLD).move_to(cd_box.get_center() + DOWN * 0.1)
    cd_group = VGroup(cd_box, cd_title, cd_num)

    sync_to(scene, 238.5)
    scene.play(FadeIn(cd_group, shift=LEFT * 0.3), run_time=0.8)

    sync_to(scene, 242.15)
    num2 = txt_en("3", size=54, color=ACCENT_AMBER, weight=BOLD).move_to(cd_num)
    scene.play(Transform(cd_num, num2), run_time=0.3)

    sync_to(scene, 243.71)
    num3 = txt_en("2", size=54, color=ACCENT_AMBER, weight=BOLD).move_to(cd_num)
    scene.play(Transform(cd_num, num3), run_time=0.3)

    sync_to(scene, 244.39)
    num4 = txt_en("1", size=54, color=ACCENT_RED, weight=BOLD).move_to(cd_num)
    scene.play(Transform(cd_num, num4), run_time=0.3)

    sync_to(scene, 246.3)
    trap_cross = load_icon("circle-x.svg", height=0.6, color=ACCENT_RED)
    trap_cross.next_to(cd_num, RIGHT, buff=0.2)
    trap_txt = txt_en("3 is TRAP!", size=18, color=ACCENT_RED, weight=BOLD).next_to(cd_box, DOWN, buff=0.2)
    scene.play(FadeIn(trap_cross, scale=1.3), FadeIn(trap_txt), run_time=0.6)

    # Rolling simulation setup
    sync_to(scene, 250.5)
    hud = metric_hud("ROTATIONS", "0.0", icon_name="clock.svg", width=2.8, height=0.85, accent_color=ACCENT_GREEN)
    hud.move_to(RIGHT * 3.5 + DOWN * 1.5)
    scene.play(FadeIn(hud), run_time=0.5)

    theta_tracker = ValueTracker(0.0)

    def get_animated_coin() -> VGroup:
        t = theta_tracker.get_value()
        angle_pos = PI / 2 - t
        dist = R + r
        pos = center_big + np.array([dist * np.cos(angle_pos), dist * np.sin(angle_pos), 0.0])
        c = make_coin(radius=r, color=ACCENT_AMBER, label="1x", arrow_color=ACCENT_RED)
        c.move_to(pos)
        c.rotate(-4.0 * t, about_point=pos)
        return c

    anim_coin = always_redraw(get_animated_coin)
    scene.remove(coin_init)
    scene.add(anim_coin)

    def get_hud_val() -> Text:
        t = theta_tracker.get_value()
        rot_val = 4.0 * t / TAU
        return txt_en(f"{rot_val:.1f} / 4", size=22, color=ACCENT_GREEN, weight=BOLD).move_to(hud.value_text)

    hud_val_redraw = always_redraw(get_hud_val)
    scene.remove(hud.value_text)
    scene.add(hud_val_redraw)

    scene.play(theta_tracker.animate.set_value(TAU), run_time=3.8, rate_func=linear)

    # Math reveal: 3 + 1 = 4
    sync_to(scene, 254.57)
    math_box = card(width=4.5, height=1.0, stroke=ACCENT_GREEN, fill=CARD)
    math_box.move_to(DOWN * 2.8)
    chk_ico = load_icon("circle-check.svg", height=0.45, color=ACCENT_GREEN)
    eq_txt = txt_en("3 (Rolls) + 1 (Orbit) = 4", size=22, color=TEXT_MAIN, weight=BOLD)
    eq_grp = VGroup(chk_ico, eq_txt).arrange(RIGHT, buff=0.2).move_to(math_box.get_center())
    res_math = VGroup(math_box, eq_grp)

    scene.play(FadeIn(res_math, shift=UP * 0.3), run_time=0.8)

    # SAT Re-scoring announcement card
    sync_to(scene, 258.7)
    rescore_card = card(width=5.8, height=1.5, stroke=ACCENT_AMBER, fill=CARD)
    rescore_card.move_to(RIGHT * 3.4 + DOWN * 0.3)
    r_txt1 = txt_hi("3 छात्रों ने गलती पकड़ी!", size=20, color=ACCENT_AMBER, weight=BOLD)
    r_txt2 = txt_hi("300,000 SAT स्कोर दोबारा निकाले गए", size=17, color=TEXT_MAIN)
    r_grp = VGroup(r_txt1, r_txt2).arrange(DOWN, buff=0.15).move_to(rescore_card.get_center())

    scene.play(
        FadeOut(cd_group),
        FadeOut(trap_cross),
        FadeOut(trap_txt),
        FadeIn(rescore_card),
        FadeIn(r_grp),
        run_time=1.0,
    )

    sync_to(scene, 264.45)
    clear_stage(scene)


def _sec_10(scene: Scene) -> None:
    """Bonus Twist: Inside a 3x Ring [264.45s -> 281.39s]"""
    # 264.45s Header
    hdr = badge("BONUS TWIST: INSIDE THE RING", icon_name="arrow-right.svg", color=ACCENT_PURPLE, height=0.6)
    hdr.to_edge(UP, buff=0.4)
    sync_to(scene, 264.45)
    scene.play(FadeIn(hdr, shift=DOWN * 0.3), run_time=0.6)

    # Ring Geometry
    R_in = 1.8
    R_out = 2.1
    r = 0.6
    center_ring = LEFT * 2.0 + DOWN * 0.2

    ring = Annulus(
        inner_radius=R_in,
        outer_radius=R_out,
        stroke_color=ACCENT_CYAN,
        stroke_width=2.0,
        fill_color="#142334",
        fill_opacity=0.8,
    )
    ring.move_to(center_ring)
    ring_lbl = txt_en("3x Ring Track", size=18, color=ACCENT_CYAN, weight=BOLD).move_to(center_ring)

    sync_to(scene, 265.57)
    scene.play(Create(ring), Write(ring_lbl), run_time=1.0)

    # HUD & Direction Cards
    hud = metric_hud("INNER ROTATIONS", "0.0", icon_name="clock.svg", width=3.2, height=0.9, accent_color=ACCENT_PURPLE)
    hud.move_to(RIGHT * 3.4 + UP * 1.0)

    dir_card = card(width=3.6, height=1.8, stroke=BORDER, fill=CARD)
    dir_card.move_to(RIGHT * 3.4 + DOWN * 1.0)
    d_t1 = txt_en("Orbit: CW (+1)", size=16, color=ACCENT_BLUE, weight=BOLD)
    d_t2 = txt_en("Self Roll: CCW (-3)", size=16, color=ACCENT_RED, weight=BOLD)
    d_t3 = txt_en("Directions OPPOSE!", size=16, color=ACCENT_AMBER, weight=BOLD)
    d_grp = VGroup(d_t1, d_t2, d_t3).arrange(DOWN, buff=0.15).move_to(dir_card.get_center())

    sync_to(scene, 270.23)
    scene.play(FadeIn(hud), FadeIn(dir_card), FadeIn(d_grp), run_time=0.8)

    # Inner Roll Animation
    theta_tracker = ValueTracker(0.0)

    def get_animated_inner_coin() -> VGroup:
        t = theta_tracker.get_value()
        angle_pos = PI / 2 - t
        dist = R_in - r
        pos = center_ring + np.array([dist * np.cos(angle_pos), dist * np.sin(angle_pos), 0.0])
        c = make_coin(radius=r, color=ACCENT_AMBER, label="1x", arrow_color=ACCENT_RED)
        c.move_to(pos)
        c.rotate(2.0 * t, about_point=pos)
        return c

    anim_inner_coin = always_redraw(get_animated_inner_coin)
    scene.add(anim_inner_coin)

    def get_hud_val() -> Text:
        t = theta_tracker.get_value()
        rot_val = 2.0 * t / TAU
        return txt_en(f"{rot_val:.1f} / 2", size=22, color=ACCENT_PURPLE, weight=BOLD).move_to(hud.value_text)

    hud_val_redraw = always_redraw(get_hud_val)
    scene.remove(hud.value_text)
    scene.add(hud_val_redraw)

    sync_to(scene, 273.3)
    scene.play(theta_tracker.animate.set_value(TAU), run_time=5.0, rate_func=linear)

    # Inner Ring Equation: 3 - 1 = 2
    sync_to(scene, 278.81)
    eq_box = card(width=4.8, height=1.0, stroke=ACCENT_PURPLE, fill=CARD)
    eq_box.move_to(DOWN * 2.8)
    chk_ico = load_icon("circle-check.svg", height=0.45, color=ACCENT_PURPLE)
    eq_txt = txt_en("3 (Rolls) - 1 (Orbit) = 2", size=22, color=TEXT_MAIN, weight=BOLD)
    eq_grp = VGroup(chk_ico, eq_txt).arrange(RIGHT, buff=0.2).move_to(eq_box.get_center())

    scene.play(FadeIn(eq_box), FadeIn(eq_grp), run_time=0.8)

    sync_to(scene, 281.39)
    clear_stage(scene)


def _sec_11(scene: Scene) -> None:
    """Real-World Twist: Earth's 365 vs 366 Rotations [281.39s -> 301.23s]"""
    # 281.39s Header
    hdr = badge("REAL WORLD: EARTH'S ORBIT", icon_name="calendar.svg", color=ACCENT_AMBER, height=0.6)
    hdr.to_edge(UP, buff=0.4)
    sync_to(scene, 281.39)
    scene.play(FadeIn(hdr, shift=DOWN * 0.3), run_time=0.6)

    # Sun & Orbital System
    sun_center = ORIGIN + DOWN * 0.2
    sun_outer = Circle(
        radius=0.75,
        stroke_color=ACCENT_AMBER,
        stroke_width=3,
        fill_color="#3a2806",
        fill_opacity=0.95,
    ).move_to(sun_center)
    sun_core = Circle(
        radius=0.55,
        stroke_color=ACCENT_AMBER,
        stroke_width=0,
        fill_color=ACCENT_AMBER,
        fill_opacity=0.8,
    ).move_to(sun_center)
    sun_lbl = txt_en("SUN", size=16, color="#000000", weight=BOLD).move_to(sun_center)
    sun_grp = VGroup(sun_outer, sun_core, sun_lbl)

    orbit_radius = 2.4
    orbit_track = DashedVMobject(
        Circle(radius=orbit_radius, stroke_color=BORDER, stroke_width=1.8),
        num_dashes=30,
    ).move_to(sun_center)

    stars = VGroup()
    for pos in [
        LEFT * 5.5 + UP * 2.5,
        RIGHT * 5.5 + UP * 2.5,
        LEFT * 5.0 + DOWN * 2.5,
        RIGHT * 5.0 + DOWN * 2.5,
    ]:
        st = Star(n=5, outer_radius=0.15, inner_radius=0.07, color=TEXT_MUTED, fill_opacity=0.6)
        st.move_to(pos)
        stars.add(st)

    scene.play(FadeIn(sun_grp), Create(orbit_track), FadeIn(stars), run_time=1.0)

    # Left Card: 365 Solar Days
    solar_card = card(width=3.2, height=1.2, stroke=ACCENT_AMBER, fill=CARD)
    solar_card.move_to(LEFT * 4.4 + UP * 0.5)
    cal_ico = load_icon("calendar.svg", height=0.4, color=ACCENT_AMBER)
    sol_title = txt_hi("सौर दिन (Sun)", size=16, color=TEXT_MUTED)
    sol_val = txt_en("365 Days", size=22, color=ACCENT_AMBER, weight=BOLD)
    sol_grp = VGroup(VGroup(cal_ico, sol_title).arrange(RIGHT, buff=0.1), sol_val).arrange(DOWN, buff=0.08).move_to(solar_card.get_center())

    sync_to(scene, 285.83)
    scene.play(FadeIn(solar_card), FadeIn(sol_grp), run_time=0.8)

    # Right Card: 366 Sidereal Rotations
    sidereal_card = card(width=3.2, height=1.2, stroke=ACCENT_CYAN, fill=CARD)
    sidereal_card.move_to(RIGHT * 4.4 + UP * 0.5)
    star_ico = load_icon("circle-check.svg", height=0.4, color=ACCENT_CYAN)
    sid_title = txt_hi("तारा घूर्णन (Stars)", size=16, color=TEXT_MUTED)
    sid_val = txt_en("366 Rotations", size=22, color=ACCENT_CYAN, weight=BOLD)
    sid_grp = VGroup(VGroup(star_ico, sid_title).arrange(RIGHT, buff=0.1), sid_val).arrange(DOWN, buff=0.08).move_to(sidereal_card.get_center())

    sync_to(scene, 289.97)
    scene.play(FadeIn(sidereal_card), FadeIn(sid_grp), run_time=0.8)

    # Earth Animation around Sun
    earth_r = 0.35
    earth_tracker = ValueTracker(0.0)

    def get_earth() -> VGroup:
        t = earth_tracker.get_value()
        ang = PI / 2 + t
        pos = sun_center + np.array([orbit_radius * np.cos(ang), orbit_radius * np.sin(ang), 0.0])
        body = Circle(
            radius=earth_r,
            stroke_color=ACCENT_BLUE,
            stroke_width=2.5,
            fill_color="#102a43",
            fill_opacity=0.95,
        ).move_to(pos)
        pointer = Line(pos, pos + UP * (earth_r * 0.8), stroke_color=ACCENT_RED, stroke_width=3)
        pointer.rotate(4.0 * t, about_point=pos)
        return VGroup(body, pointer)

    earth_anim = always_redraw(get_earth)
    scene.add(earth_anim)

    sync_to(scene, 292.01)
    scene.play(earth_tracker.animate.set_value(TAU), run_time=6.5, rate_func=linear)

    # Equation at bottom: 365 + 1 = 366
    sync_to(scene, 299.17)
    eq_box = card(width=5.8, height=1.0, stroke=ACCENT_AMBER, fill=CARD)
    eq_box.move_to(DOWN * 2.8)
    eq_txt = txt_en("365 (Solar Days) + 1 (Orbit) = 366 (Star Spins)", size=19, color=TEXT_MAIN, weight=BOLD)
    eq_txt.move_to(eq_box.get_center())

    scene.play(FadeIn(eq_box, shift=UP * 0.2), FadeIn(eq_txt), run_time=0.8)

    sync_to(scene, 301.23)
    clear_stage(scene)


def _sec_12(scene: Scene) -> None:
    """Takeaway, Challenge & Outro [301.23s -> 321.12s]"""
    # 301.23s Header
    hdr = badge("INTUITION VS TRUTH", icon_name="coins.svg", color=ACCENT_AMBER, height=0.6)
    hdr.to_edge(UP, buff=0.4)
    sync_to(scene, 301.23)
    scene.play(FadeIn(hdr, shift=DOWN * 0.3), run_time=0.6)

    # 306.5s Identical coins rolling demo
    coin_fixed = make_coin(radius=0.9, color=ACCENT_AMBER, label="A", arrow_color=ACCENT_BLUE)
    coin_fixed.move_to(LEFT * 1.6 + UP * 0.5)

    sync_to(scene, 306.5)
    scene.play(FadeIn(coin_fixed), run_time=0.8)

    roll_tracker = ValueTracker(0.0)

    def get_rolling_coin() -> VGroup:
        t = roll_tracker.get_value()
        c_a = LEFT * 1.6 + UP * 0.5
        dist = 1.8
        ang = PI / 2 - t
        pos = c_a + np.array([dist * np.cos(ang), dist * np.sin(ang), 0.0])
        cb = make_coin(radius=0.9, color=ACCENT_AMBER, label="B", arrow_color=ACCENT_RED)
        cb.move_to(pos)
        cb.rotate(-2.0 * t, about_point=pos)
        return cb

    anim_cb = always_redraw(get_rolling_coin)
    scene.add(anim_cb)

    scene.play(roll_tracker.animate.set_value(TAU), run_time=6.0, rate_func=linear)

    # 314.0s Choice Pills
    sync_to(scene, 314.0)
    pill_1 = card(width=2.6, height=1.0, stroke=ACCENT_RED, fill=CARD)
    p1_ico = load_icon("circle-x.svg", height=0.35, color=ACCENT_RED)
    p1_txt = txt_en("Guessed 1", size=18, color=ACCENT_RED, weight=BOLD)
    p1_grp = VGroup(p1_ico, p1_txt).arrange(RIGHT, buff=0.15).move_to(pill_1.get_center())
    grp_pill_1 = VGroup(pill_1, p1_grp).move_to(LEFT * 2.2 + DOWN * 1.8)

    pill_2 = card(width=2.6, height=1.0, stroke=ACCENT_GREEN, fill=CARD)
    p2_ico = load_icon("circle-check.svg", height=0.35, color=ACCENT_GREEN)
    p2_txt = txt_en("Guessed 2", size=18, color=ACCENT_GREEN, weight=BOLD)
    p2_grp = VGroup(p2_ico, p2_txt).arrange(RIGHT, buff=0.15).move_to(pill_2.get_center())
    grp_pill_2 = VGroup(pill_2, p2_grp).move_to(RIGHT * 2.2 + DOWN * 1.8)

    scene.play(FadeIn(grp_pill_1, shift=UP * 0.2), FadeIn(grp_pill_2, shift=UP * 0.2), run_time=0.8)

    # 317.3s Pulse choice pills
    sync_to(scene, 317.3)
    scene.play(grp_pill_1.animate.scale(1.1), run_time=0.3)
    scene.play(
        grp_pill_1.animate.scale(1.0 / 1.1),
        grp_pill_2.animate.scale(1.1),
        run_time=0.4,
    )
    scene.play(grp_pill_2.animate.scale(1.0 / 1.1), run_time=0.3)

    # 318.57s Outro / Like & Subscribe
    sync_to(scene, 318.57)
    outro_card = card(width=6.6, height=1.3, stroke=ACCENT_AMBER, fill=CARD)
    outro_card.move_to(DOWN * 0.2)
    o_ico = load_icon("coins.svg", height=0.5, color=ACCENT_AMBER)
    o_txt = txt_hi("वीडियो पसंद आया तो Like और Subscribe करें!", size=20, color=TEXT_MAIN, weight=BOLD)
    o_grp = VGroup(o_ico, o_txt).arrange(RIGHT, buff=0.2).move_to(outro_card.get_center())

    scene.remove(anim_cb)
    scene.play(
        FadeOut(hdr),
        FadeOut(coin_fixed),
        FadeOut(grp_pill_1),
        FadeOut(grp_pill_2),
        FadeIn(outro_card),
        FadeIn(o_grp),
        run_time=1.0,
    )

    sync_to(scene, 321.12)
    clear_stage(scene)


def render(scene: Scene) -> None:
    """Master Entry Point for Part 3 (225.59s -> 321.12s)."""
    _sec_09(scene)
    _sec_10(scene)
    _sec_11(scene)
    _sec_12(scene)
