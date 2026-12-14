from __future__ import annotations

import numpy as np
from manim import *
from common import (
    ACCENT_AMBER,
    ACCENT_BLUE,
    ACCENT_CYAN,
    ACCENT_GREEN,
    ACCENT_PURPLE,
    ACCENT_RED,
    BORDER,
    CARD,
    TEXT_MAIN,
    TEXT_MUTED,
    badge,
    card,
    clear_stage,
    load_icon,
    make_coin,
    sync_to,
    txt_en,
    txt_hi,
)


def _sec_05_rolling_straight_road(scene: Scene) -> None:
    """Method 1A: Rolling on a Straight Road vs. Curved Circle (102.56s -> 132.22s)."""
    # 1. Section Header Badge
    header = badge(
        "METHOD 1: STRAIGHT ROAD vs. CURVED CIRCLE",
        icon_name="car.svg",
        color=ACCENT_BLUE,
        font_size=16,
    )
    header.to_edge(UP, buff=0.40)
    scene.play(FadeIn(header, shift=DOWN * 0.2), run_time=0.8)

    # 2. Setup Flat Road Geometry
    r_coin = 0.85
    c_len = float(TAU * r_coin)  # ~5.34 units representing 10 cm
    x_start = -c_len / 2.0
    x_end = c_len / 2.0
    y_road = -1.15
    y_coin = y_road + r_coin

    road_base = Line(
        np.array([-3.4, y_road, 0.0]),
        np.array([3.4, y_road, 0.0]),
        stroke_color=BORDER,
        stroke_width=4.0,
    )
    road_contact = Line(
        np.array([x_start, y_road, 0.0]),
        np.array([x_end, y_road, 0.0]),
        stroke_color=ACCENT_AMBER,
        stroke_width=5.5,
    )

    tick_start = Line(
        np.array([x_start, y_road - 0.15, 0.0]),
        np.array([x_start, y_road + 0.15, 0.0]),
        stroke_color=ACCENT_AMBER,
        stroke_width=2.5,
    )
    tick_end = Line(
        np.array([x_end, y_road - 0.15, 0.0]),
        np.array([x_end, y_road + 0.15, 0.0]),
        stroke_color=ACCENT_AMBER,
        stroke_width=2.5,
    )

    lbl_0 = txt_en("0 cm", size=16, color=TEXT_MUTED).next_to(
        tick_start, DOWN, buff=0.15
    )
    lbl_10 = txt_en("10 cm", size=16, color=ACCENT_AMBER, weight=BOLD).next_to(
        tick_end, DOWN, buff=0.15
    )

    center_track = DashedLine(
        np.array([x_start, y_coin, 0.0]),
        np.array([x_end, y_coin, 0.0]),
        stroke_color=ACCENT_CYAN,
        stroke_width=3.0,
        dash_length=0.16,
    )

    # Initial Coin
    coin = make_coin(radius=r_coin, label="A", color=ACCENT_AMBER)
    coin.move_to(np.array([x_start, y_coin, 0.0]))

    scene.play(
        Create(road_base),
        Create(tick_start),
        Create(tick_end),
        Write(lbl_0),
        Write(lbl_10),
        FadeIn(coin, shift=RIGHT * 0.3),
        run_time=2.2,
    )

    # 3. Roll Coin across Flat Road (106.0s -> 113.5s)
    base_coin = make_coin(radius=r_coin, label="A", color=ACCENT_AMBER)

    def roll_updater(mob: VMobject, alpha: float) -> None:
        c = base_coin.copy()
        c.rotate(-TAU * alpha, about_point=ORIGIN)
        cur_x = interpolate(x_start, x_end, alpha)
        c.move_to(np.array([cur_x, y_coin, 0.0]))
        mob.become(c)

    scene.play(
        UpdateFromAlphaFunc(coin, roll_updater, rate_func=linear),
        Create(road_contact, rate_func=linear),
        Create(center_track, rate_func=linear),
        run_time=7.5,
    )

    # 4. Confirmation HUD (113.5s -> 119.5s)
    hud_box = card(width=8.6, height=1.05, stroke=BORDER)
    hud_box.move_to(np.array([0.0, -2.45, 0.0]))
    hud_txt = txt_en(
        "Flat Road:  Contact Rim (10 cm)  ==  Center Path (10 cm)  ->  1 Full Turn",
        size=18,
        color=TEXT_MAIN,
        weight=BOLD,
    ).move_to(hud_box.get_center())
    hud_group = VGroup(hud_box, hud_txt)

    scene.play(FadeIn(hud_group, shift=UP * 0.2), run_time=1.0)
    scene.wait(4.8)

    # 5. Transition to Circular Fixed Road (119.5s -> 132.22s)
    p_bot = np.array([0.0, -0.65, 0.0])
    p_top = np.array([0.0, -0.65 + 2 * r_coin, 0.0])

    fixed_coin = make_coin(
        radius=r_coin,
        label="B",
        color=BORDER,
        fill_color="#101520",
        with_ticks=True,
        with_arrow=False,
    ).move_to(p_bot)

    rim_circ_lbl = txt_en("Fixed Rim = 10 cm", size=16, color=ACCENT_AMBER).next_to(
        fixed_coin, DOWN, buff=0.20
    )

    curved_orbit = DashedVMobject(
        Circle(radius=2 * r_coin, color=ACCENT_CYAN, stroke_width=3.2).move_to(p_bot),
        num_dashes=38,
    )

    curved_prompt = badge(
        "CURVED ROAD: HOW FAR DOES THE CENTER TRAVEL NOW?",
        icon_name="coins.svg",
        color=ACCENT_AMBER,
        font_size=15,
    ).move_to(np.array([0.0, 2.25, 0.0]))

    scene.play(
        FadeOut(road_base),
        FadeOut(road_contact),
        FadeOut(center_track),
        FadeOut(tick_start),
        FadeOut(tick_end),
        FadeOut(lbl_0),
        FadeOut(lbl_10),
        FadeOut(hud_group),
        run_time=1.2,
    )

    coin.target = make_coin(radius=r_coin, label="A", color=ACCENT_AMBER).move_to(
        p_top
    )
    scene.play(
        MoveToTarget(coin),
        FadeIn(fixed_coin, shift=UP * 0.3),
        Write(rim_circ_lbl),
        FadeIn(curved_prompt, shift=DOWN * 0.2),
        run_time=2.0,
    )

    scene.play(Create(curved_orbit), run_time=2.5)

    sync_to(scene, 132.22)
    clear_stage(scene)


def _sec_06_center_path_2x(scene: Scene) -> None:
    """Method 1B: The Center's 2x Orbit Path (132.22s -> 167.54s)."""
    # 1. Section Header
    header = badge(
        "METHOD 1: THE 2r RADIUS GEOMETRY",
        icon_name="calculator.svg",
        color=ACCENT_CYAN,
        font_size=16,
    )
    header.to_edge(UP, buff=0.40)
    scene.play(FadeIn(header, shift=DOWN * 0.2), run_time=0.8)

    # 2. Setup Coins shifted left
    r_coin = 0.85
    p_b = np.array([-2.2, -0.65, 0.0])
    p_contact = np.array([-2.2, -0.65 + r_coin, 0.0])
    p_t = np.array([-2.2, -0.65 + 2 * r_coin, 0.0])

    coin_b = make_coin(
        radius=r_coin,
        label="B",
        color=BORDER,
        fill_color="#101520",
        with_ticks=True,
        with_arrow=False,
    ).move_to(p_b)

    coin_a = make_coin(radius=r_coin, label="A", color=ACCENT_AMBER).move_to(p_t)
    lbl_b_rim = txt_en("Rim: 10 cm", size=15, color=ACCENT_AMBER).next_to(
        coin_b, DOWN, buff=0.18
    )

    scene.play(
        FadeIn(coin_b),
        FadeIn(coin_a),
        Write(lbl_b_rim),
        run_time=1.4,
    )

    # 3. Step-by-Step Radial Segments (137.40s & 140.78s)
    sync_to(scene, 137.40)
    seg1 = Line(p_b, p_contact, stroke_color=ACCENT_AMBER, stroke_width=6.0)
    dot_b = Dot(p_b, color=ACCENT_AMBER, radius=0.08)
    dot_c = Dot(p_contact, color=ACCENT_AMBER, radius=0.08)
    lbl_r1 = txt_en("r", size=22, color=ACCENT_AMBER, weight=BOLD).next_to(
        seg1, LEFT, buff=0.16
    )

    scene.play(Create(seg1), FadeIn(dot_b), FadeIn(dot_c), Write(lbl_r1), run_time=1.8)

    sync_to(scene, 140.78)
    seg2 = Line(p_contact, p_t, stroke_color=ACCENT_CYAN, stroke_width=6.0)
    dot_t = Dot(p_t, color=ACCENT_CYAN, radius=0.08)
    lbl_r2 = txt_en("r", size=22, color=ACCENT_CYAN, weight=BOLD).next_to(
        seg2, LEFT, buff=0.16
    )

    scene.play(Create(seg2), FadeIn(dot_t), Write(lbl_r2), run_time=1.8)

    # 4. Bracket Distance as 2r (143.94s)
    sync_to(scene, 143.94)
    brace = BraceBetweenPoints(
        np.array([-2.55, p_t[1], 0.0]),
        np.array([-2.55, p_b[1], 0.0]),
        direction=LEFT,
    )
    brace_lbl = txt_en("2r (Double Radius)", size=16, color=ACCENT_GREEN, weight=BOLD)
    brace_lbl.next_to(brace, LEFT, buff=0.12)

    scene.play(Create(brace), Write(brace_lbl), run_time=1.8)

    # 5. Sweep 2r Arm to trace Orbit (147.00s)
    sync_to(scene, 147.00)
    radial_arm = Line(p_b, p_t, stroke_color=ACCENT_CYAN, stroke_width=3.5)
    orbit_ring = DashedVMobject(
        Circle(radius=2 * r_coin, color=ACCENT_CYAN, stroke_width=3.2).move_to(p_b),
        num_dashes=40,
    )

    scene.play(
        Rotate(radial_arm, angle=-TAU, about_point=p_b, rate_func=linear),
        Create(orbit_ring, rate_func=linear),
        run_time=4.2,
    )
    scene.play(FadeOut(radial_arm), run_time=0.4)

    # 6. Comparison Cards on Right (152.00s)
    sync_to(scene, 152.00)
    card_rim = card(width=5.1, height=1.30, stroke=BORDER).move_to(
        np.array([2.55, 0.85, 0.0])
    )
    lbl_c1_hdr = txt_en(
        "FIXED RIM / निचला घेरा", size=13, color=TEXT_MUTED, weight=BOLD
    )
    lbl_c1_val = txt_en(
        "Circumference = 10 cm  ->  1x", size=18, color=ACCENT_AMBER, weight=BOLD
    )
    c1_content = (
        VGroup(lbl_c1_hdr, lbl_c1_val)
        .arrange(DOWN, buff=0.12)
        .move_to(card_rim.get_center())
    )
    grp_c1 = VGroup(card_rim, c1_content)

    card_ctr = card(width=5.1, height=1.30, stroke=BORDER).move_to(
        np.array([2.55, -0.75, 0.0])
    )
    lbl_c2_hdr = txt_en(
        "CENTER TRAJECTORY / सेंटर का रास्ता",
        size=13,
        color=TEXT_MUTED,
        weight=BOLD,
    )
    lbl_c2_val = txt_en(
        "Orbit = 20 cm (2x Radius)  ->  2x!", size=18, color=ACCENT_CYAN, weight=BOLD
    )
    c2_content = (
        VGroup(lbl_c2_hdr, lbl_c2_val)
        .arrange(DOWN, buff=0.12)
        .move_to(card_ctr.get_center())
    )
    grp_c2 = VGroup(card_ctr, c2_content)

    scene.play(
        FadeIn(grp_c1, shift=LEFT * 0.3),
        FadeIn(grp_c2, shift=LEFT * 0.3),
        run_time=1.8,
    )

    # 7. Orbit Markers: Halfway = 1, Full = 2 (157.00s)
    sync_to(scene, 157.00)
    p_half = np.array([-2.2, p_b[1] - 2 * r_coin, 0.0])
    dot_half = Dot(p_half, color=ACCENT_CYAN, radius=0.09)
    lbl_half = txt_en("10 cm = Turn 1", size=14, color=ACCENT_CYAN, weight=BOLD)
    lbl_half.next_to(dot_half, DOWN, buff=0.12)

    dot_full = Dot(p_t, color=ACCENT_GREEN, radius=0.09)
    lbl_full = txt_en("20 cm = Turn 2", size=14, color=ACCENT_GREEN, weight=BOLD)
    lbl_full.next_to(dot_full, UP, buff=0.12)

    scene.play(
        FadeIn(dot_half),
        Write(lbl_half),
        FadeIn(dot_full),
        Write(lbl_full),
        run_time=2.2,
    )

    # 8. Contrast: Dim Rim with circle-x, Glow Center with circle-check (162.34s)
    sync_to(scene, 162.34)
    ico_x = load_icon("circle-x.svg", height=0.45, color=ACCENT_RED).next_to(
        card_rim, RIGHT, buff=0.15
    )
    ico_check = load_icon(
        "circle-check.svg", height=0.45, color=ACCENT_GREEN
    ).next_to(card_ctr, RIGHT, buff=0.15)

    takeaway = badge(
        "True rotations are governed by the center's path, not the rim!",
        icon_name="circle-check.svg",
        color=ACCENT_GREEN,
        font_size=15,
    ).move_to(np.array([0.0, -2.65, 0.0]))

    scene.play(
        card_rim.animate.set_stroke(ACCENT_RED, opacity=0.6),
        FadeIn(ico_x),
        card_ctr.animate.set_stroke(ACCENT_GREEN, width=2.6),
        FadeIn(ico_check),
        FadeIn(takeaway, shift=UP * 0.2),
        run_time=2.2,
    )

    sync_to(scene, 167.54)
    clear_stage(scene)


def _sec_07_pure_sliding(scene: Scene) -> None:
    """Method 2A: Pure Sliding Without Rolling (167.54s -> 200.82s)."""
    # 1. Section Header Badge
    header = badge(
        "METHOD 2: SEPARATING ROLL vs. ORBIT",
        icon_name="coins.svg",
        color=ACCENT_PURPLE,
        font_size=16,
    )
    header.to_edge(UP, buff=0.40)
    scene.play(FadeIn(header, shift=DOWN * 0.2), run_time=0.8)

    # 2. Setup Centered Stacked Coins
    r_coin = 0.85
    d_orbit = 2 * r_coin
    p_b = np.array([0.0, -0.65, 0.0])
    p_t = np.array([0.0, -0.65 + d_orbit, 0.0])

    coin_b = make_coin(
        radius=r_coin,
        label="B",
        color=BORDER,
        fill_color="#101520",
        with_ticks=True,
        with_arrow=False,
    ).move_to(p_b)

    coin_a = make_coin(radius=r_coin, label="A", color=ACCENT_AMBER).move_to(p_t)

    scene.play(FadeIn(coin_b), FadeIn(coin_a), run_time=1.4)

    # 3. Dual Motion Indicators at Top (174.50s)
    sync_to(scene, 174.50)
    badge_roll = badge(
        "ROLLING: ACTIVE",
        icon_name="coins.svg",
        color=ACCENT_CYAN,
        font_size=15,
    ).move_to(np.array([-2.4, 2.20, 0.0]))

    badge_orbit = badge(
        "ORBITING: ACTIVE",
        icon_name="arrow-right.svg",
        color=ACCENT_PURPLE,
        font_size=15,
    ).move_to(np.array([2.4, 2.20, 0.0]))

    scene.play(
        FadeIn(badge_roll, shift=DOWN * 0.2),
        FadeIn(badge_orbit, shift=DOWN * 0.2),
        run_time=1.8,
    )

    # 4. Turn Rolling OFF (183.32s)
    sync_to(scene, 183.32)
    badge_roll_off = badge(
        "ROLLING: OFF (LOCKED)",
        icon_name="lock.svg",
        color=ACCENT_RED,
        font_size=15,
    ).move_to(np.array([-2.4, 2.20, 0.0]))

    # Icy glow highlight on top coin rim
    icy_rim = Circle(
        radius=r_coin,
        stroke_color="#7dd3fc",
        stroke_width=4.5,
    ).move_to(p_t)

    scene.play(
        Transform(badge_roll, badge_roll_off),
        Create(icy_rim),
        run_time=1.5,
    )

    # 5. Witness Arrow Focus (186.84s)
    sync_to(scene, 186.84)
    guide_circle = DashedVMobject(
        Circle(radius=d_orbit, color=ACCENT_CYAN, stroke_width=2.2).move_to(p_b),
        num_dashes=36,
    )
    arrow_focus_lbl = txt_hi(
        "तीर पर नजर रखो: सिक्का लुढ़केगा नहीं, सिर्फ सरकेगा",
        size=18,
        color=ACCENT_AMBER,
        weight=BOLD,
    ).move_to(np.array([0.0, -2.45, 0.0]))

    scene.play(Create(guide_circle), FadeIn(arrow_focus_lbl), run_time=1.5)

    # 6. Silent Observation Window: Pure Sliding 360 Clockwise (188.70s -> 197.04s)
    sync_to(scene, 188.70)
    base_coin_a = make_coin(radius=r_coin, label="A", color=ACCENT_AMBER)

    ghost_right = (
        make_coin(
            radius=r_coin,
            label="A",
            color=ACCENT_AMBER,
            arrow_color=ACCENT_AMBER,
        )
        .rotate(-PI / 2, about_point=ORIGIN)
        .move_to(p_b + RIGHT * d_orbit)
        .set_opacity(0.35)
    )

    ghost_bottom = (
        make_coin(
            radius=r_coin,
            label="A",
            color=ACCENT_AMBER,
            arrow_color=ACCENT_AMBER,
        )
        .rotate(-PI, about_point=ORIGIN)
        .move_to(p_b + DOWN * d_orbit)
        .set_opacity(0.35)
    )

    ghost_left = (
        make_coin(
            radius=r_coin,
            label="A",
            color=ACCENT_AMBER,
            arrow_color=ACCENT_AMBER,
        )
        .rotate(-3 * PI / 2, about_point=ORIGIN)
        .move_to(p_b + LEFT * d_orbit)
        .set_opacity(0.35)
    )

    lbl_q1 = txt_en("Right (1/4)", size=13, color=TEXT_MUTED).next_to(
        ghost_right, RIGHT, buff=0.10
    )
    lbl_q2 = txt_en("Down (1/2)", size=13, color=TEXT_MUTED).next_to(
        ghost_bottom, DOWN, buff=0.10
    )
    lbl_q3 = txt_en("Left (3/4)", size=13, color=TEXT_MUTED).next_to(
        ghost_left, LEFT, buff=0.10
    )

    def slide_updater(mob: VMobject, alpha: float) -> None:
        c = base_coin_a.copy()
        # In pure sliding, arrow rotates exactly with orbital angle
        c.rotate(-TAU * alpha, about_point=ORIGIN)
        theta = PI / 2 - TAU * alpha
        pos = p_b + np.array([d_orbit * np.cos(theta), d_orbit * np.sin(theta), 0.0])
        c.move_to(pos)
        mob.become(c)

    # Animate sliding over ~8.34 seconds with ghost markers appearing
    scene.play(
        UpdateFromAlphaFunc(coin_a, slide_updater, rate_func=linear),
        icy_rim.animate.move_to(p_t),
        run_time=8.34,
    )
    scene.play(
        FadeIn(ghost_right),
        FadeIn(lbl_q1),
        FadeIn(ghost_bottom),
        FadeIn(lbl_q2),
        FadeIn(ghost_left),
        FadeIn(lbl_q3),
        run_time=0.8,
    )

    # 7. Takeaway Flash (197.04s -> 200.82s)
    sync_to(scene, 197.04)
    res_card = card(width=8.4, height=1.15, stroke=ACCENT_GREEN, stroke_width=2.4)
    res_card.move_to(np.array([0.0, -2.45, 0.0]))
    res_txt = txt_en(
        "0 ROLLS  +  1 ORBIT  =  1 FULL ROTATION IN SPACE!",
        size=19,
        color=TEXT_MAIN,
        weight=BOLD,
    ).move_to(res_card.get_center())
    grp_res = VGroup(res_card, res_txt)

    scene.play(
        FadeOut(arrow_focus_lbl),
        FadeIn(grp_res, shift=UP * 0.2),
        run_time=1.2,
    )

    sync_to(scene, 200.82)
    clear_stage(scene)


def _sec_08_moon_analogy_and_sum(scene: Scene) -> None:
    """Method 2B: The Moon Analogy & 1 + 1 = 2 (200.82s -> 225.59s)."""
    # 1. Section Header Badge
    header = badge(
        "METHOD 2B: THE MOON ANALOGY & 1 + 1 = 2",
        icon_name="coins.svg",
        color=ACCENT_BLUE,
        font_size=16,
    )
    header.to_edge(UP, buff=0.40)
    scene.play(FadeIn(header, shift=DOWN * 0.2), run_time=0.8)

    # 2. Earth-Moon System Setup (201.50s -> 204.34s)
    p_earth = np.array([0.0, -0.45, 0.0])
    d_moon = 1.85

    earth_disk = Circle(
        radius=0.92,
        stroke_color=ACCENT_BLUE,
        stroke_width=3.6,
        fill_color="#0d2137",
        fill_opacity=0.98,
    ).move_to(p_earth)

    earth_patch = Circle(
        radius=0.55,
        stroke_color=ACCENT_GREEN,
        stroke_width=2.0,
        fill_color="#14532d",
        fill_opacity=0.60,
    ).move_to(p_earth + np.array([-0.12, 0.10, 0.0]))

    earth_txt = txt_en("EARTH / पृथ्वी", size=15, color=TEXT_MAIN, weight=BOLD).move_to(
        p_earth
    )
    earth_grp = VGroup(earth_disk, earth_patch, earth_txt)

    moon_orbit_track = DashedVMobject(
        Circle(radius=d_moon, color=ACCENT_CYAN, stroke_width=2.2).move_to(p_earth),
        num_dashes=40,
    )

    # Moon at initial top position
    p_moon_init = p_earth + UP * d_moon
    moon_disk = Circle(
        radius=0.42,
        stroke_color="#94a3b8",
        stroke_width=2.4,
        fill_color="#1e293b",
        fill_opacity=0.98,
    )
    moon_crater = Circle(
        radius=0.10,
        stroke_color="#64748b",
        stroke_width=1.2,
        fill_color="#334155",
        fill_opacity=0.75,
    ).move_to(np.array([0.12, 0.08, 0.0]))
    moon_arrow = Arrow(
        start=ORIGIN,
        end=UP * 0.42,
        buff=0,
        color=ACCENT_RED,
        stroke_width=3.6,
        max_tip_length_to_length_ratio=0.35,
    )
    moon_base = VGroup(moon_disk, moon_crater, moon_arrow)
    moon_mob = moon_base.copy().move_to(p_moon_init)

    scene.play(
        FadeIn(earth_grp, shift=UP * 0.2),
        Create(moon_orbit_track),
        FadeIn(moon_mob, shift=DOWN * 0.2),
        run_time=2.2,
    )

    # 3. Animate Tidally Locked Moon Orbit (204.34s -> 210.00s)
    sync_to(scene, 204.34)

    def moon_orbit_func(mob: VMobject, alpha: float) -> None:
        m = moon_base.copy()
        # Moon always points red arrow outward radially (tidally locked)
        m.rotate(-TAU * alpha, about_point=ORIGIN)
        th = PI / 2 - TAU * alpha
        pos = p_earth + np.array(
            [d_moon * np.cos(th), d_moon * np.sin(th), 0.0]
        )
        m.move_to(pos)
        mob.become(m)

    moon_card = card(width=8.4, height=1.05, stroke=BORDER).move_to(
        np.array([0.0, -2.55, 0.0])
    )
    moon_txt = txt_hi(
        "चांद हमेशा एक ही चेहरा दिखाता है -> 1 चक्कर में 1 बार खुद भी घूमता है!",
        size=17,
        color=ACCENT_CYAN,
    ).move_to(moon_card.get_center())
    grp_moon_info = VGroup(moon_card, moon_txt)

    scene.play(
        UpdateFromAlphaFunc(moon_mob, moon_orbit_func, rate_func=linear),
        FadeIn(grp_moon_info, shift=UP * 0.2),
        run_time=5.66,
    )

    # 4. Morph Back to Two Coins & Turn Rolling Back ON (213.93s)
    sync_to(scene, 213.93)
    r_coin = 0.85
    d_orbit = 2 * r_coin
    p_b = np.array([0.0, -0.65, 0.0])
    p_t = np.array([0.0, -0.65 + d_orbit, 0.0])

    coin_b = make_coin(
        radius=r_coin,
        label="B",
        color=BORDER,
        fill_color="#101520",
        with_ticks=True,
        with_arrow=False,
    ).move_to(p_b)

    coin_a = make_coin(radius=r_coin, label="A", color=ACCENT_AMBER).move_to(p_t)

    badge_roll_on = badge(
        "ROLL: ON (+1)",
        icon_name="circle-check.svg",
        color=ACCENT_GREEN,
        font_size=15,
    ).move_to(np.array([-2.4, 2.20, 0.0]))

    badge_orbit_on = badge(
        "ORBIT: ON (+1)",
        icon_name="circle-check.svg",
        color=ACCENT_GREEN,
        font_size=15,
    ).move_to(np.array([2.4, 2.20, 0.0]))

    scene.play(
        FadeOut(earth_grp),
        FadeOut(moon_mob),
        FadeOut(moon_orbit_track),
        FadeOut(grp_moon_info),
        FadeIn(coin_b),
        FadeIn(coin_a),
        FadeIn(badge_roll_on, shift=DOWN * 0.2),
        FadeIn(badge_orbit_on, shift=DOWN * 0.2),
        run_time=1.8,
    )

    # 5. Combined Rolling + Orbiting Animation (216.73s -> 220.91s)
    sync_to(scene, 216.73)
    base_coin_a = make_coin(radius=r_coin, label="A", color=ACCENT_AMBER)

    def full_roll_orbit(mob: VMobject, alpha: float) -> None:
        c = base_coin_a.copy()
        # 1 roll + 1 orbit = 2 full rotations in space!
        c.rotate(-2 * TAU * alpha, about_point=ORIGIN)
        th = PI / 2 - TAU * alpha
        pos = p_b + np.array([d_orbit * np.cos(th), d_orbit * np.sin(th), 0.0])
        c.move_to(pos)
        mob.become(c)

    scene.play(
        UpdateFromAlphaFunc(coin_a, full_roll_orbit, rate_func=linear),
        run_time=4.18,
    )

    # 6. Grand Reveal Equation: 1 + 1 = 2 (220.91s -> 225.59s)
    sync_to(scene, 220.91)
    eq_card = card(
        width=8.8,
        height=1.35,
        stroke=ACCENT_AMBER,
        stroke_width=2.5,
    ).move_to(np.array([0.0, -2.40, 0.0]))

    eq_p1 = txt_en("1 (Rolling)", size=20, color=ACCENT_CYAN, weight=BOLD)
    eq_plus = txt_en("  +  ", size=22, color=TEXT_MAIN, weight=BOLD)
    eq_p2 = txt_en(
        "1 (Hidden Orbit)", size=20, color=ACCENT_GREEN, weight=BOLD
    )
    eq_eq = txt_en("  =  ", size=22, color=TEXT_MAIN, weight=BOLD)
    eq_res = txt_en("2 FULL TURNS!", size=23, color=ACCENT_AMBER, weight=BOLD)

    eq_content = (
        VGroup(eq_p1, eq_plus, eq_p2, eq_eq, eq_res)
        .arrange(RIGHT, buff=0.08)
        .move_to(eq_card.get_center())
    )
    grp_equation = VGroup(eq_card, eq_content)

    mystery_solved = badge(
        "THE MYSTERY SOLVED: 1 + 1 = 2",
        icon_name="circle-check.svg",
        color=ACCENT_AMBER,
        font_size=16,
    ).move_to(np.array([0.0, 1.45, 0.0]))

    scene.play(
        FadeIn(grp_equation, shift=UP * 0.25),
        FadeIn(mystery_solved, shift=DOWN * 0.2),
        run_time=1.8,
    )

    sync_to(scene, 225.59)
    clear_stage(scene)


def render(scene: Scene) -> None:
    """Part 2 master timeline execution (102.56s -> 225.59s)."""
    _sec_05_rolling_straight_road(scene)
    _sec_06_center_path_2x(scene)
    _sec_07_pure_sliding(scene)
    _sec_08_moon_analogy_and_sum(scene)
