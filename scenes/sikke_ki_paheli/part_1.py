from __future__ import annotations

from manim import *
from common import *


def create_rolling_coin_mobject(alpha_val: float) -> VGroup:
    """
    Constructs the rolling coin at orbit angle alpha_val (in radians, 0 = 12 o'clock, PI = 6 o'clock).
    Total rotation of coin around its center = 2 * alpha_val clockwise.
    """
    center = np.array([2.10 * np.sin(alpha_val), 2.10 * np.cos(alpha_val), 0.0])

    outer = Circle(
        radius=1.05,
        stroke_color=ACCENT_AMBER,
        stroke_width=3.6,
        fill_color="#18140c",
        fill_opacity=0.96,
    )
    outer.move_to(center)

    inner = Circle(
        radius=1.05 * 0.82,
        stroke_color=ACCENT_AMBER,
        stroke_width=1.2,
        stroke_opacity=0.45,
    )
    inner.move_to(center)

    ticks = VGroup()
    total_rot = 2.0 * alpha_val
    for i in range(12):
        base_angle = i * (TAU / 12.0) - total_rot
        u_dir = np.array([np.cos(base_angle), np.sin(base_angle), 0.0])
        t_line = Line(
            center + 1.05 * 0.84 * u_dir,
            center + 1.05 * 0.96 * u_dir,
            stroke_color=ACCENT_AMBER,
            stroke_width=2.0,
        )
        ticks.add(t_line)

    arrow_dir = np.array([np.sin(total_rot), np.cos(total_rot), 0.0])
    arrow = Arrow(
        start=center,
        end=center + 0.72 * arrow_dir,
        buff=0,
        color=ACCENT_RED,
        stroke_width=4.5,
        max_tip_length_to_length_ratio=0.32,
    )

    lbl = txt_en("A", size=22, color=ACCENT_AMBER, weight=BOLD)
    lbl.move_to(center - 0.35 * arrow_dir)

    return VGroup(outer, inner, ticks, arrow, lbl)


def make_dynamic_rot_hud(alpha_val: float) -> VGroup:
    rot_count = alpha_val / PI
    val_str = f"{rot_count:.1f} Turns"
    return metric_hud(
        "ROTATIONS",
        val_str,
        icon_name="arrow-right.svg",
        width=3.2,
        height=0.95,
        accent_color=ACCENT_RED,
    )


def make_dynamic_orbit_hud(alpha_val: float) -> VGroup:
    pct = int(round((alpha_val / (2 * PI)) * 100))
    val_str = f"{pct}%"
    return metric_hud(
        "ORBIT",
        val_str,
        icon_name="clock.svg",
        width=3.2,
        height=0.95,
        accent_color=ACCENT_CYAN,
    )


def render(scene: Scene) -> None:
    scene.camera.background_color = BG

    # =========================================================================
    # SECTION 1: The Two-Coin Puzzle Setup (0.00s -> 29.92s)
    # =========================================================================
    sync_to(scene, 1.0)
    title_badge = badge(
        "COIN PARADOX / सिक्का पहेली",
        icon_name="coins.svg",
        color=ACCENT_BLUE,
        height=0.6,
        font_size=18,
    )
    title_badge.to_edge(UP, buff=0.35)
    scene.play(FadeIn(title_badge, shift=DOWN * 0.3), run_time=0.8)

    # 5.0s: Pop in two identical coins stacked vertically
    sync_to(scene, 5.0)
    coin_bottom = make_coin(
        radius=1.05, color=ACCENT_AMBER, label="B", with_arrow=False
    )
    coin_bottom.move_to(ORIGIN)

    coin_top = make_coin(
        radius=1.05, color=ACCENT_AMBER, label="A", with_arrow=True
    )
    coin_top.move_to(UP * 2.10)

    scene.play(
        FadeIn(coin_bottom, scale=0.8),
        FadeIn(coin_top, scale=0.8),
        run_time=1.2,
    )

    eq_label = badge(
        "R₁ = R₂ (Equal Coins)",
        color=ACCENT_GREEN,
        height=0.45,
        font_size=15,
    )
    eq_label.move_to(LEFT * 3.8 + UP * 2.10)
    scene.play(Create(eq_label), run_time=0.8)

    # 11.5s: Pin bottom coin with lock badge
    sync_to(scene, 11.5)
    lock_badge = badge(
        "FIXED / चिपका हुआ",
        icon_name="lock.svg",
        color=ACCENT_RED,
        height=0.48,
        font_size=15,
        is_hindi=True,
    )
    lock_badge.move_to(LEFT * 3.8 + ORIGIN)

    lock_ring = Circle(
        radius=1.12, color=ACCENT_RED, stroke_width=2.5, stroke_opacity=0.8
    )
    lock_ring.move_to(coin_bottom.get_center())

    scene.play(
        FadeIn(lock_badge, shift=RIGHT * 0.3),
        Create(lock_ring),
        run_time=1.0,
    )

    # 15.5s: Trace faint clockwise dashed orbit ring around bottom coin
    sync_to(scene, 15.5)
    orbit_path = DashedVMobject(
        Circle(radius=2.10, color=ACCENT_CYAN, stroke_width=2.0), num_dashes=36
    )
    orbit_path.move_to(ORIGIN)

    orbit_label = txt_hi("नो-स्लिप पाथ (No-slip path)", size=16, color=ACCENT_CYAN)
    orbit_label.move_to(RIGHT * 3.8 + DOWN * 0.5)

    scene.play(
        Create(orbit_path),
        Write(orbit_label),
        run_time=1.5,
    )

    # 24.0s: Pulse self-rotation arrow around top coin's own center
    sync_to(scene, 24.0)
    spin_arrow = CurvedArrow(
        start_point=coin_top.get_center() + RIGHT * 1.35 + UP * 0.3,
        end_point=coin_top.get_center() + RIGHT * 1.35 + DOWN * 0.3,
        angle=-TAU / 3,
        color=ACCENT_PURPLE,
        stroke_width=3.5,
    )
    spin_text = txt_hi("खुद का चक्कर?", size=16, color=ACCENT_PURPLE)
    spin_text.next_to(spin_arrow, RIGHT, buff=0.2)

    scene.play(
        Create(spin_arrow),
        FadeIn(spin_text),
        run_time=1.2,
    )

    # 28.5s: Slide in right-side intuition prompt card
    sync_to(scene, 28.5)
    prompt_card = card(width=3.2, height=1.5, stroke=ACCENT_AMBER)
    prompt_title = txt_hi("कितने चक्कर?", size=16, color=TEXT_MUTED, weight=BOLD)
    prompt_val = txt_en("1 Turn ?", size=28, color=ACCENT_AMBER, weight=BOLD)
    prompt_content = VGroup(prompt_title, prompt_val).arrange(DOWN, buff=0.12)
    prompt_content.move_to(prompt_card.get_center())
    prompt_group = VGroup(prompt_card, prompt_content)
    prompt_group.move_to(RIGHT * 4.5 + UP * 1.8)

    scene.play(FadeIn(prompt_group, shift=LEFT * 0.4), run_time=0.8)

    sync_to(scene, 29.92)
    clear_stage(scene)

    # =========================================================================
    # SECTION 2: The 1982 SAT Tease & Equal-Rim Illusion (29.92s -> 54.96s)
    # =========================================================================
    sec2_badge = badge(
        "THE 1982 SAT ERROR",
        icon_name="calculator.svg",
        color=ACCENT_BLUE,
        height=0.55,
        font_size=18,
    )
    sec2_badge.to_edge(UP, buff=0.35)
    scene.play(FadeIn(sec2_badge, shift=DOWN * 0.2), run_time=0.6)

    # 30.5s: Lock HUD card "Guess: 1"
    sync_to(scene, 30.5)
    guess_hud = metric_hud(
        "YOUR GUESS",
        "1 Rotation",
        icon_name="coins.svg",
        width=3.2,
        height=0.95,
        accent_color=ACCENT_AMBER,
    )
    guess_hud.move_to(RIGHT * 4.3 + UP * 2.0)
    scene.play(FadeIn(guess_hud, shift=LEFT * 0.3), run_time=0.8)

    # 34.0s: SAT 1982 Exam Card on Left
    sync_to(scene, 34.0)
    sat_bg = card(width=4.8, height=3.6, stroke=BORDER, fill=CARD)
    sat_title = txt_en("SAT EXAM (1982)", size=18, color=ACCENT_BLUE, weight=BOLD)

    opt_a = txt_en("A)  1 Rotation", size=15, color=TEXT_MAIN)
    opt_b = txt_en("B)  3 Rotations", size=15, color=TEXT_MAIN)
    opt_c = txt_en("C)  4 Rotations", size=15, color=TEXT_MAIN)
    opt_d = txt_en("D)  1/2 Rotation", size=15, color=TEXT_MAIN)

    opts_vgroup = VGroup(opt_a, opt_b, opt_c, opt_d).arrange(
        DOWN, aligned_edge=LEFT, buff=0.18
    )
    sat_card_content = VGroup(sat_title, opts_vgroup).arrange(DOWN, buff=0.28)
    sat_card_content.move_to(sat_bg.get_center())
    sat_card_full = VGroup(sat_bg, sat_card_content)
    sat_card_full.move_to(LEFT * 3.5 + DOWN * 0.2)

    scene.play(FadeIn(sat_card_full, shift=RIGHT * 0.4), run_time=1.0)

    # 39.1s: Flash alert highlight / Error stamp
    sync_to(scene, 39.1)
    error_badge = badge(
        "ALL OPTIONS WRONG!",
        icon_name="circle-x.svg",
        color=ACCENT_RED,
        height=0.50,
        font_size=15,
    )
    error_badge.move_to(sat_card_full.get_center() + DOWN * 0.1)

    error_box = RoundedRectangle(
        corner_radius=0.12,
        width=4.4,
        height=3.2,
        stroke_color=ACCENT_RED,
        stroke_width=2.5,
        fill_color=BG,
        fill_opacity=0.35,
    )
    error_box.move_to(sat_card_full.get_center())

    scene.play(
        Create(error_box),
        FadeIn(error_badge, scale=1.15),
        run_time=1.2,
    )

    # 45.5s: Clear SAT card, place both coins side-by-side
    sync_to(scene, 45.5)
    scene.play(
        FadeOut(sat_card_full),
        FadeOut(error_box),
        FadeOut(error_badge),
        run_time=0.8,
    )

    coin_left = make_coin(
        radius=0.9, color=ACCENT_AMBER, label="Coin 1", with_arrow=False
    )
    coin_left.move_to(LEFT * 2.5 + UP * 0.6)

    coin_right = make_coin(
        radius=0.9, color=ACCENT_CYAN, label="Coin 2", with_arrow=False
    )
    coin_right.move_to(RIGHT * 2.5 + UP * 0.6)

    lbl_equal = txt_hi("दोनों सिक्कों की परिधि बराबर है", size=18, color=TEXT_MAIN)
    lbl_equal.move_to(UP * 2.2)

    scene.play(
        FadeIn(coin_left, shift=RIGHT * 0.3),
        FadeIn(coin_right, shift=LEFT * 0.3),
        Write(lbl_equal),
        run_time=1.0,
    )

    # 50.0s: Unroll circumferences into two parallel lines
    sync_to(scene, 50.0)
    line_len = 5.2

    line_1 = Line(
        LEFT * (line_len / 2),
        RIGHT * (line_len / 2),
        stroke_color=ACCENT_AMBER,
        stroke_width=4.0,
    )
    line_1.move_to(DOWN * 0.6)
    label_c1 = txt_en("C₁ = 2πR", size=15, color=ACCENT_AMBER, weight=BOLD)
    label_c1.next_to(line_1, LEFT, buff=0.3)

    line_2 = Line(
        LEFT * (line_len / 2),
        RIGHT * (line_len / 2),
        stroke_color=ACCENT_CYAN,
        stroke_width=4.0,
    )
    line_2.move_to(DOWN * 1.5)
    label_c2 = txt_en("C₂ = 2πR", size=15, color=ACCENT_CYAN, weight=BOLD)
    label_c2.next_to(line_2, LEFT, buff=0.3)

    intuition_text = badge(
        "परिधि 1 : 1 ⟹ चक्कर = 1 ?",
        icon_name="coins.svg",
        color=ACCENT_AMBER,
        height=0.48,
        font_size=15,
        is_hindi=True,
    )
    intuition_text.move_to(DOWN * 2.4)

    scene.play(
        Create(line_1),
        FadeIn(label_c1),
        Create(line_2),
        FadeIn(label_c2),
        run_time=1.5,
    )
    scene.play(FadeIn(intuition_text, shift=UP * 0.2), run_time=0.8)

    sync_to(scene, 54.96)
    clear_stage(scene)

    # =========================================================================
    # SECTION 3: The Red-Arrow Halfway Shock (54.96s -> 81.12s)
    # =========================================================================
    sec3_badge = badge(
        "LIVE TEST: THE WITNESS ARROW",
        icon_name="arrow-right.svg",
        color=ACCENT_RED,
        height=0.55,
        font_size=18,
    )
    sec3_badge.to_edge(UP, buff=0.35)
    scene.play(FadeIn(sec3_badge, shift=DOWN * 0.2), run_time=0.6)

    # 55.5s: Setup fixed coin at origin and HUDs
    sync_to(scene, 55.5)
    coin_fixed = make_coin(
        radius=1.05, color=ACCENT_AMBER, label="B", with_arrow=False
    )
    coin_fixed.move_to(ORIGIN)

    fixed_tag = badge(
        "FIXED / चिपका",
        icon_name="lock.svg",
        color=ACCENT_RED,
        height=0.45,
        font_size=14,
        is_hindi=True,
    )
    fixed_tag.move_to(LEFT * 3.6 + ORIGIN)

    alpha_tracker = ValueTracker(0.0)

    rolling_coin_mob = always_redraw(
        lambda: create_rolling_coin_mobject(alpha_tracker.get_value())
    )
    rot_hud_mob = always_redraw(
        lambda: make_dynamic_rot_hud(alpha_tracker.get_value()).move_to(
            RIGHT * 4.4 + UP * 1.5
        )
    )
    orbit_hud_mob = always_redraw(
        lambda: make_dynamic_orbit_hud(alpha_tracker.get_value()).move_to(
            RIGHT * 4.4 + UP * 0.2
        )
    )

    scene.play(
        FadeIn(coin_fixed),
        FadeIn(fixed_tag),
        run_time=0.8,
    )

    # 58.0s: Reveal top rolling coin with red witness arrow
    sync_to(scene, 58.0)
    scene.play(
        FadeIn(rolling_coin_mob),
        FadeIn(rot_hud_mob),
        FadeIn(orbit_hud_mob),
        run_time=1.0,
    )

    # 62.0s: Roll top coin clockwise from 12 o'clock (alpha=0) to 6 o'clock (alpha=PI)
    sync_to(scene, 62.0)
    scene.play(
        alpha_tracker.animate.set_value(PI),
        run_time=5.5,
        rate_func=linear,
    )

    # 67.5s: Freeze at 6 o'clock (50% orbit). Red arrow is upright again!
    sync_to(scene, 67.5)
    freeze_ring = Circle(
        radius=1.2, color=ACCENT_RED, stroke_width=3.0, stroke_opacity=0.9
    )
    freeze_ring.move_to(DOWN * 2.10)

    halfway_badge = badge(
        "50% ओर्बिट = 1 पूरा चक्कर!",
        icon_name="circle-check.svg",
        color=ACCENT_GREEN,
        height=0.50,
        font_size=15,
        is_hindi=True,
    )
    halfway_badge.move_to(LEFT * 3.8 + DOWN * 1.5)

    scene.play(
        Create(freeze_ring),
        FadeIn(halfway_badge, shift=RIGHT * 0.3),
        run_time=1.2,
    )

    # 74.6s: Accentuate question about second half
    sync_to(scene, 74.6)
    remaining_q = txt_hi("बाकी 50% में क्या होगा?", size=18, color=ACCENT_AMBER)
    remaining_q.move_to(LEFT * 3.8 + DOWN * 2.3)
    scene.play(Write(remaining_q), run_time=1.2)

    sync_to(scene, 81.12)
    scene.play(
        FadeOut(freeze_ring),
        FadeOut(halfway_badge),
        FadeOut(remaining_q),
        run_time=0.4,
    )

    # =========================================================================
    # SECTION 4: Full Orbit Reveal: Total = 2 (81.12s -> 102.56s)
    # =========================================================================
    sec4_badge = badge(
        "FULL ORBIT: TOTAL = 2 TURNS",
        icon_name="circle-check.svg",
        color=ACCENT_GREEN,
        height=0.55,
        font_size=18,
    )
    sec4_badge.to_edge(UP, buff=0.35)
    scene.play(Transform(sec3_badge, sec4_badge), run_time=0.4)

    # 81.5s: Resume rolling from 6 o'clock (alpha=PI) to 12 o'clock (alpha=2*PI)
    sync_to(scene, 81.5)
    scene.play(
        alpha_tracker.animate.set_value(2 * PI),
        run_time=4.0,
        rate_func=linear,
    )

    # 86.0s: Reached 12 o'clock! Total = 2 turns. Stamp wrong guess.
    sync_to(scene, 86.0)
    guess_wrong_badge = badge(
        "GUESS 1: INCORRECT",
        icon_name="circle-x.svg",
        color=ACCENT_RED,
        height=0.50,
        font_size=15,
    )
    guess_wrong_badge.move_to(LEFT * 4.2 + UP * 1.8)

    scene.play(FadeIn(guess_wrong_badge, shift=RIGHT * 0.3), run_time=1.0)

    # 91.5s: Flash mystery prompt "1 != 2"
    sync_to(scene, 91.5)
    mystery_txt = txt_hi(
        "1 ≠ 2 : दूसरा चक्कर कहाँ से आया?", size=20, color=ACCENT_AMBER, weight=BOLD
    )
    mystery_txt.move_to(UP * 2.1)
    scene.play(FadeIn(mystery_txt, scale=1.1), run_time=1.2)

    # 97.5s: Display two method cards at lower canvas
    sync_to(scene, 97.5)
    card1_bg = card(width=4.8, height=1.3, stroke=ACCENT_BLUE)
    card1_b = badge(
        "METHOD 1: CENTER PATH",
        icon_name="chart-column.svg",
        color=ACCENT_BLUE,
        height=0.42,
        font_size=13,
    )
    card1_t = txt_hi("केंद्र का रास्ता", size=14, color=TEXT_MUTED)
    card1_cnt = VGroup(card1_b, card1_t).arrange(DOWN, buff=0.1)
    card1_cnt.move_to(card1_bg.get_center())
    card1 = VGroup(card1_bg, card1_cnt)
    card1.move_to(LEFT * 3.0 + DOWN * 2.2)

    card2_bg = card(width=4.8, height=1.3, stroke=ACCENT_CYAN)
    card2_b = badge(
        "METHOD 2: ROLL + ORBIT",
        icon_name="trending-up.svg",
        color=ACCENT_CYAN,
        height=0.42,
        font_size=13,
    )
    card2_t = txt_hi("घूर्णन + परिक्रमा", size=14, color=TEXT_MUTED)
    card2_cnt = VGroup(card2_b, card2_t).arrange(DOWN, buff=0.1)
    card2_cnt.move_to(card2_bg.get_center())
    card2 = VGroup(card2_bg, card2_cnt)
    card2.move_to(RIGHT * 3.0 + DOWN * 2.2)

    scene.play(
        FadeIn(card1, shift=UP * 0.3),
        FadeIn(card2, shift=UP * 0.3),
        run_time=1.5,
    )

    sync_to(scene, 102.56)
    clear_stage(scene)
