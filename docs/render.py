#!/usr/bin/env python3
"""Render docs/pipelines.svg and docs/terraform.svg (stdlib only): python3 docs/render.py

Same draw.io-like style as alva-p/homelab's network diagram. Icons are fetched once into
docs/.icons/ (gitignored) and inlined, because GitHub shows SVGs as <img>, which cannot load files.
"""
import html
import pathlib
import re
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "pipelines.svg"
CACHE = HERE / ".icons"
SI = "https://cdn.jsdelivr.net/npm/simple-icons@latest/icons/{}.svg"
COLORS = {  # zone fill, zone border
    "orange": ("#fdebd3", "#e8912d"), "blue": ("#dcebfa", "#4c8bd6"), "purple": ("#ece1f5", "#8e5bb5"),
    "gray": ("#eeeeee", "#8a8a8a"), "green": ("#dff2e1", "#4fa35b"), "slate": ("#f8f9fa", "#5b6270"),
}
INK, MUTED, FONT = "#1f2328", "#59636e", "Inter,Segoe UI,Helvetica,Arial,sans-serif"
ITEM_H, ZONE_HEAD = 34, 46
W, H = 1600, 560

ZONES = {  # id: (x, y, w, color, title, note, items[(name, sub, "slug#hex")])
    "triggers": (50, 120, 250, "gray", "Triggers", "the repo's own short ci.yml", [
        ("push to main", "build, scan and publish", "github#181717"),
        ("pull request", "everything except publish", "github#181717"),
        ("weekly schedule", "rebuild for base image + OS patches", "githubactions#2088FF"),
        ("manual run", "workflow_dispatch", "githubactions#2088FF"),
        ("Dependabot PR", "actions, base image, npm", "dependabot#025E8C")]),
    "test": (340, 120, 290, "blue", "test", "python-ci · node-ci · bash-ci", [
        ("ruff · pytest", "the project's own rule set", "python#3776AB"),
        ("npm ci · build · test", "lockfile required", "nodedotjs#5FA04E"),
        ("shellcheck · compose config", "with each .env.example", "gnubash#4EAA25")]),
    "security": (340, 302, 290, "purple", "security", "runs in parallel with test", [
        ("gitleaks", "the whole git history", "git#F05032"),
        ("dependency review", "pull requests · fail on high", "github#181717"),
        ("CodeQL", "actions · python · javascript", "github#181717")]),
    "image": (670, 120, 300, "orange", "image", "docker-ci · after test passes", [
        ("hadolint", "Dockerfile lint", "docker#2496ED"),
        ("docker build, once", "tag sha-xxxxxxx + source labels", "docker#2496ED"),
        ("Trivy scan", "the same image · fail on fixable CRITICAL", "trivy#1904DA"),
        ("push to GHCR", ":sha-xxxxxxx + :main · main only", "github#181717")]),
    "merge": (670, 336, 300, "green", "dependabot-auto-merge", "on pull requests", [
        ("patch bumps merge themselves", "once test · security · image pass", "dependabot#025E8C")]),
    "homelab": (1250, 120, 300, "green", "homelab", "systemd timers, no inbound access", [
        ("image-deploy@<app>.timer", "every 5 min: pull :main", "linux#FCC624"),
        ("docker compose up --wait", "recreate · wait for healthcheck", "docker#2496ED"),
        ("rollback", "unhealthy → previous image (-prev tag)", "docker#2496ED"),
        ("image-scan.timer", "daily Trivy on every running image", "trivy#1904DA")]),
}

esc = lambda s: html.escape(str(s), quote=True)


def icon(spec, x, y, size=22):
    slug, _, color = spec.partition("#")
    path = CACHE / f"si-{slug}.svg"
    if not path.exists():
        CACHE.mkdir(exist_ok=True)
        with urllib.request.urlopen(SI.format(slug), timeout=20) as r:
            path.write_bytes(r.read())
    # Inline vector, not <image href="data:...">: raw.githubusercontent.com serves SVGs with
    # CSP default-src 'none', which blocks data: images when the file is opened on its own.
    inner = re.sub(r"<title>.*?</title>", "", re.search(r"<svg[^>]*>(.*)</svg>", path.read_text(), re.S).group(1))
    return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="#{color}">{inner}</svg>'


def rect(x, y, w, h, fill="#fff", stroke=INK, sw=1.5, r=8, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'


def text(x, y, s, size=13, color=INK, weight=400, anchor="start", italic=False):
    st = ' font-style="italic"' if italic else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" '
            f'text-anchor="{anchor}"{st}>{esc(s)}</text>')


def label(x, y, s, anchor="start"):
    return text(x, y, s, 11, MUTED, 600, anchor).replace("<text ", '<text paint-order="stroke" stroke="#fff" stroke-width="4" ', 1)


def zone(zid, zones=ZONES):
    x, y, w, color, title, note, items = zones[zid]
    fill, border = COLORS[color]
    out = [rect(x, y, w, ZONE_HEAD + len(items) * ITEM_H + 10, fill, border, 2, 10, "7 5"),
           text(x + 14, y + 22, title, 15, border, 700), text(x + 14, y + 38, note, 11, MUTED, italic=True)]
    for i, (name, sub, spec) in enumerate(items):
        iy = y + ZONE_HEAD + i * ITEM_H
        out += [icon(spec, x + 14, iy + 4), text(x + 46, iy + 15, name, 13.5, INK, 600), text(x + 46, iy + 29, sub, 11, MUTED)]
    return "".join(out)


def mid(zid, side, zones=ZONES):  # point on a zone's edge, vertically centred
    x, y, w, *_, items = zones[zid]
    h = ZONE_HEAD + len(items) * ITEM_H + 10
    return (x + (w if side == "r" else 0), y + h / 2) if side in "lr" else (x + w / 2, y + h)


def arrow(points, style="flow"):
    d = "M" + " L".join(f"{x},{y}" for x, y in points)
    a = {"flow": f'stroke="{INK}" stroke-width="2"', "pull": 'stroke="#7d8590" stroke-width="1.8" stroke-dasharray="2 4" stroke-linecap="round"'}[style]
    return f'<path d="{d}" fill="none" stroke-linejoin="round" {a} marker-end="url(#ah-{style})"/>'


def cloud(cx, cy, w, h, title, lines, spec):
    r = h * 0.42
    blobs = [(cx - w * 0.28, cy + h * 0.1, r * 0.8), (cx, cy - h * 0.12, r), (cx + w * 0.28, cy + h * 0.08, r * 0.85),
             (cx - w * 0.12, cy + h * 0.18, r * 0.8), (cx + w * 0.12, cy + h * 0.18, r * 0.8)]
    base = f'<rect x="{cx - w * 0.36}" y="{cy}" width="{w * 0.72}" height="{h * 0.42}" rx="{h * 0.2}"'
    out = [f'<circle cx="{a}" cy="{b}" r="{c}" fill="none" stroke="#5b6270" stroke-width="4"/>' for a, b, c in blobs]
    out.append(base + ' fill="none" stroke="#5b6270" stroke-width="4"/>')
    out += [f'<circle cx="{a}" cy="{b}" r="{c}" fill="#fff"/>' for a, b, c in blobs]
    out += [base + ' fill="#fff"/>', icon(spec, cx - 11, cy - h * 0.32), text(cx, cy + 8, title, 15, INK, 700, "middle")]
    out += [text(cx, cy + 24 + i * 14, ln, 11, MUTED, 400, "middle") for i, ln in enumerate(lines)]
    return "".join(out)


def render():
    defs = "".join(
        f'<marker id="ah-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for k, c in (("flow", INK), ("pull", "#7d8590")))
    out = [f"<defs>{defs}</defs>",
           # boundaries
           rect(30, 60, 960, 420, *COLORS["slate"], 2, 14, "10 6"), icon("githubactions#2088FF", 48, 74, 26),
           text(84, 93, "GitHub Actions · alva-p/pipelines@v1", 17, INK, 700),
           text(972, 93, "permissions: {} · actions pinned to SHAs · no secrets", 11.5, MUTED, 400, "end", True),
           rect(1230, 60, 340, 420, *COLORS["slate"], 2, 14, "10 6"), icon("linux#1f2328", 1248, 74, 26),
           text(1284, 93, "homelab", 17, INK, 700),
           cloud(1110, 196, 190, 110, "GHCR", ["ghcr.io/alva-p/<app>", ":main · :sha-xxxxxxx"], "github#181717")]
    out += [zone(z) for z in ZONES]

    # job order
    tr, (tl_x, tl_y), (sl_x, sl_y) = mid("triggers", "r"), mid("test", "l"), mid("security", "l")
    out += [arrow([tr, (320, tr[1]), (320, tl_y), (tl_x - 2, tl_y)]), arrow([(320, tr[1]), (320, sl_y), (sl_x - 2, sl_y)])]
    (ar, ay), (il, iy) = mid("test", "r"), mid("image", "l")
    out += [arrow([(ar, ay), (650, ay), (650, iy), (il - 2, iy)]), label(653, ay - 6, "needs")]
    (sr, sy), (ml, my) = mid("security", "r"), mid("merge", "l")
    out += [arrow([(sr, sy), (650, sy), (650, my), (ml - 2, my)])]
    out += [arrow([mid("image", "r"), (1012, iy)]), label(1000, iy - 8, "push", "end")]
    # the homelab pulls; GitHub never reaches in
    (hl, hy) = mid("homelab", "l")
    out += [arrow([(hl, iy), (1208, iy)], "pull"), label(1229, iy - 8, "pull", "middle")]
    disc_y = 384
    hb = mid("homelab", "b")
    out += [arrow([hb, (hb[0], disc_y - 2)], "pull"), label(hb[0] + 8, (hb[1] + disc_y) / 2 + 4, "on rollback")]
    out += [rect(1250, disc_y, 300, 62, "#fff", INK, 1.5, 8), icon("discord#5865F2", 1262, disc_y + 12, 26),
            text(1298, disc_y + 28, "Discord alert", 15, INK, 700),
            text(1298, disc_y + 46, "which app, which image, rolled back", 11.5, MUTED)]

    # legend + caption
    ly = 516
    out += [arrow([(30, ly), (78, ly)]), text(88, ly + 4, "job order (needs)", 12),
            arrow([(230, ly), (278, ly)], "pull"), text(288, ly + 4, "pulled by the host · alert", 12)]
    for i, (c, name) in enumerate([("blue", "test"), ("purple", "security"), ("orange", "image"), ("green", "merge · deploy")]):
        x = 500 + i * 110
        out.append(rect(x, ly - 7, 14, 14, *COLORS[c], 1.5, 3) + text(x + 20, ly + 4, name, 11.5))
    out.append(text(W - 30, ly + 4, "Build once · scan what you ship · the host pulls, CI never pushes into it",
                    11.5, MUTED, 400, "end", True))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 40 {W} {H - 40}" width="{W}" height="{H - 40}" '
            f'font-family="{FONT}" role="img" aria-label="CI/CD flow of alva-p/pipelines">'
            f'<rect y="40" width="{W}" height="{H}" fill="#fff"/>{"".join(out)}</svg>')

TF_ZONES = {
    "triggers": (50, 120, 250, "gray", "Triggers", "the repo's own short workflow", [
        ("pull request", "plan and cost on the PR", "github#181717"),
        ("push to main", "plan, approval, apply", "github#181717"),
        ("weekly schedule", "drift check", "githubactions#2088FF")]),
    "check": (340, 120, 290, "blue", "check", "every run", [
        ("fmt · validate", "terraform fmt -check, init -backend=false", "terraform#844FBA"),
        ("tflint", "provider rules, unused declarations", "terraform#844FBA"),
        ("Checkov", "misconfigurations → code scanning", "paloaltonetworks#FA582D")]),
    "plan": (670, 120, 300, "purple", "plan", "after check passes", [
        ("terraform plan", "-detailed-exitcode: changes or not", "terraform#844FBA"),
        ("Infracost", "monthly cost, base branch vs PR", "infracost#DB44B8"),
        ("PR comment", "plan + cost, updated in place", "github#181717")]),
    "drift": (670, 336, 300, "gray", "drift", "on the weekly schedule", [
        ("plan has changes → run fails", "someone changed the cloud by hand", "githubactions#2088FF")]),
    "apply": (1010, 120, 300, "orange", "apply", "push to main · opt-in", [
        ("environment approval", "required reviewers on GitHub", "github#181717"),
        ("re-plan and diff", "stops if it differs from the reviewed plan", "terraform#844FBA"),
        ("terraform apply", "one at a time per root", "terraform#844FBA")]),
}


def render_terraform():
    z = TF_ZONES
    defs = "".join(
        f'<marker id="ah-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for k, c in (("flow", INK), ("pull", "#7d8590")))
    out = [f"<defs>{defs}</defs>",
           rect(30, 60, 1300, 420, *COLORS["slate"], 2, 14, "10 6"), icon("githubactions#2088FF", 48, 74, 26),
           text(84, 93, "GitHub Actions · alva-p/pipelines/terraform.yml@v1", 17, INK, 700),
           text(1312, 466, "permissions: {} · actions pinned to SHAs · no stored cloud keys", 11.5, MUTED, 400, "end", True),
           cloud(1460, 236, 200, 116, "AWS", ["role assumed through OIDC", "credentials last one job"], "amazonwebservices#232F3E")]
    out += [zone(k, z) for k in z]

    tr, (cl, cy) = mid("triggers", "r", z), mid("check", "l", z)
    out += [arrow([tr, (cl - 2, cy)])]
    (cr, _), (pl, py) = mid("check", "r", z), mid("plan", "l", z)
    out += [arrow([(cr, py), (pl - 2, py)]), label((cr + pl) / 2, py - 8, "needs", "middle")]
    (pr, _), (al, ay) = mid("plan", "r", z), mid("apply", "l", z)
    out += [arrow([(pr, ay), (al - 2, ay)]), label((pr + al) / 2, ay - 8, "main", "middle")]
    (pbx, pby), dy = mid("plan", "b", z), z["drift"][1]
    out += [arrow([(pbx, pby), (pbx, dy - 2)]), label(pbx + 8, (pby + dy) / 2 + 4, "schedule")]
    (ar, ay2) = mid("apply", "r", z)
    out += [arrow([(ar, ay2), (1372, ay2)]), label(1351, ay2 - 8, "OIDC", "middle")]
    # plan reads the live state too
    out += [arrow([(820, 120), (820, 106), (1460, 106), (1460, 170)], "pull"), label(1140, 101, "plan reads state", "middle")]
    # the binary plan never leaves the job
    out += [rect(1010, 336, 300, 72, "#fff", INK, 1.5, 8),
            text(1024, 360, "Only the text plan is shared", 14, INK, 700),
            text(1024, 378, "the binary plan embeds state and secrets,", 11.5, MUTED),
            text(1024, 394, "so it is never uploaded as an artifact", 11.5, MUTED)]

    ly = 516
    out += [arrow([(30, ly), (78, ly)]), text(88, ly + 4, "job order", 12),
            arrow([(190, ly), (238, ly)], "pull"), text(248, ly + 4, "reads", 12)]
    for i, (c, name) in enumerate([("blue", "check"), ("purple", "plan"), ("orange", "apply"), ("gray", "drift")]):
        x = 340 + i * 100
        out.append(rect(x, ly - 7, 14, 14, *COLORS[c], 1.5, 3) + text(x + 20, ly + 4, name, 11.5))
    out.append(text(W - 30, ly + 4, "Nobody applies a plan they did not see · drift is a failed run, not a surprise",
                    11.5, MUTED, 400, "end", True))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 40 {W} {H - 40}" width="{W}" height="{H - 40}" '
            f'font-family="{FONT}" role="img" aria-label="Terraform flow of alva-p/pipelines">'
            f'<rect y="40" width="{W}" height="{H}" fill="#fff"/>{"".join(out)}</svg>')


if __name__ == "__main__":
    OUT.write_text(render())
    (HERE / "terraform.svg").write_text(render_terraform())
    print("wrote docs/pipelines.svg and docs/terraform.svg")
