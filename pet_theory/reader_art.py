"""Small two-ink cover plates derived from the pack ID and question."""

import hashlib
import random
import re


def _rain(rng: random.Random) -> str:
    """A screenprinted roofline. Keep the tower and umbrella legible across seeds."""
    rain = "".join(
        f'<path d="M{x + rng.randrange(-8, 9)} {y + rng.randrange(-7, 8)}l-11 24"/>'
        for y in range(110, 340, 39)
        for x in range(60, 560, 28)
        if rng.random() < 0.79
    )
    houses = []
    x = 26
    while x < 495:
        w, y = rng.randrange(28, 49), rng.randrange(276, 322)
        houses.append(f'<path d="M{x} 357V{y}l{w // 2} -24L{x + w} {y}V357Z"/>')
        for s in range(x + 6, x + w - 5, 10):
            for t in range(y + 5, 343, 19):
                if rng.random() < 0.84:
                    houses.append(f'<path fill="var(--paper)" d="M{s} {t}h5v11h-5Z"/>')
        x += w + 3
    ripples = "".join(
        f'<path d="M{rng.randrange(25, 490)} {rng.randrange(359, 402)}'
        f'h{rng.randrange(15, 85)}"/>'
        for _ in range(52)
    )
    return f"""
    <circle cx="{rng.randrange(345, 412)}" cy="146" r="127" fill="var(--orange)"/>
    <path d="M42 169C-2 169 10 101 56 105C52 66 97 38 134 63
         C170-10 264 21 265 76C300 59 342 83 337 119C403 104 398 169 360 169Z"/>
    <path d="M45 146Q65 110 112 131Q125 88 164 112Q214 51 272 109Q316 90 340 145Z"
          fill="url(#specks)"/>
    <g stroke="var(--blue)" stroke-width="4">{rain}</g>
    <g fill="currentColor">
        <path d="M353 353V250H348L359 231V203H356L366 190V159L376 112L386 159V190L396 203H393V231
                 L404 250H399V353M376 121V94L390 98L376 102"/>
        <path fill="var(--paper)" d="M365 262h5v43h-5Zm16 0h5v43h-5Zm-15-52h6v19h-6Zm14 0h6v19h-6Z"/>
        <circle cx="376" cy="175" r="9" fill="var(--paper)"/>
        <path fill="none" stroke="currentColor" stroke-width="3" d="M376 168v7l5 4"/>
        {"".join(houses)}
        <path d="M17 348H562L533 364H145L35 354Z"/>
        <g stroke="currentColor" stroke-width="3">{ripples}</g>
    </g>
    <g transform="rotate({rng.randrange(10, 22)} 175 290)">
        <path d="M173 166V363Q173 393 146 393Q121 393 121 366"
              fill="none" stroke="var(--paper)" stroke-width="20"/>
        <path d="M173 166V363Q173 393 146 393Q121 393 121 366"
              fill="none" stroke="currentColor" stroke-width="12" stroke-linecap="round"/>
        <path fill="var(--blue)" stroke="var(--paper)" stroke-width="5"
              d="M13 302C18 128 326 130 333 302Q299 265 260 296Q173 246 88 296Q52 265 13 302Z"/>
        <path fill="url(#specks)" d="M32 271Q41 213 149 186Q82 209 75 276Z"/>
        <path stroke="var(--paper)" stroke-width="4" fill="none"
              d="M88 295Q96 209 173 174Q241 205 260 295"/>
    </g>"""


def _orbit(rng: random.Random) -> str:
    """A woven orbital diagram with a different period and phase for each question."""
    count = rng.randint(18, 30)
    minor = rng.randint(42, 98)
    tilt = rng.randrange(-26, 50)
    traces = "".join(
        f'<ellipse rx="186" ry="{minor}" transform="rotate({180 * i / count:.2f})"/>'
        for i in range(count)
    )
    stars = "".join(
        f'<path transform="translate({x} {y}) scale({rng.randint(6, 14)})" '
        'd="M-1 0Q0 0 0-1Q0 0 1 0Q0 0 0 1Q0 0-1 0"/>'
        for x, y in ((55, 187), (89, 310), (458, 59), (515, 104), (485, 357))
    )
    return f"""
    <circle fill="var(--orange)" cx="{rng.randrange(215, 370)}" cy="207" r="{rng.randrange(120, 171)}"/>
    <circle fill="url(#specks)" cx="237" cy="185" r="149"/>
    {stars}
    <g transform="translate(287 208) rotate({tilt})">
        <g fill="none" stroke="currentColor" stroke-width="2">{traces}</g>
        <circle fill="var(--blue)" r="{minor - 10}"/>
        <g transform="rotate(-16)">
            <ellipse rx="264" ry="68" fill="none" stroke="var(--blue)" stroke-width="4"/>
            <circle cx="-262" r="19" fill="var(--blue)"/>
            <circle cx="256" cy="16" r="10"/>
        </g>
    </g>"""


def plate(pack: dict) -> str:
    seed = hashlib.sha256(f"{pack['id']}\n{pack['question']}".encode()).digest()
    rng = random.Random(seed)
    subject = f"{pack['question']} {pack['paper']['title']}"
    weather = re.search(
        r"\b(rain|raining|rainfall|precipitation|weather|storm|monsoon)\b",
        subject,
        re.I,
    )
    drawing = _rain(rng) if weather else _orbit(rng)
    return f"""<svg class="plate" viewBox="0 0 580 420" fill="currentColor" aria-hidden="true">
        <defs><pattern id="specks" width="5" height="5" patternUnits="userSpaceOnUse"
                       patternTransform="rotate(25)">
            <circle fill="var(--paper)" cx="2" cy="2" r="1.25"/>
        </pattern></defs>{drawing}
    </svg>"""
