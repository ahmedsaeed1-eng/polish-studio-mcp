"""Pure, deterministic design-token checks and proposal generation."""
from typing import Literal
from math import isfinite

from pydantic import BaseModel, Field, ConfigDict, field_validator

Hex = str
Kind = Literal["dashboard", "landing", "ecommerce"]
Role = Literal["caption", "body", "h3", "h2", "h1"]
Priority = Literal["high", "medium", "low"]
WEIGHTS = {"contrast": 35, "type": 20, "spacing": 15, "shape": 10,
           "motion": 10, "layout": 10}
ROLE_ORDER = ("caption", "body", "h3", "h2", "h1")


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Brief(StrictModel):
    kind: Kind = "dashboard"
    density: Literal["compact", "balanced", "airy"] = "balanced"
    mood: Literal["calm", "bold", "warm"] = "calm"
    theme: Literal["light", "dark"] = "light"


class Tokens(StrictModel):
    background: Hex
    surface: Hex
    text: Hex
    muted: Hex
    accent: Hex
    on_accent: Hex
    fonts: dict[Role, float]
    spacing: list[float] = Field(min_length=1, max_length=12)
    radius: list[float] = Field(min_length=1, max_length=8)
    motion_ms: float = Field(ge=0, le=3000)
    reduced_motion: bool
    line_height: float = Field(ge=0.5, le=4)
    columns: int = Field(ge=1, le=16)
    mobile_columns: int = Field(ge=1, le=16)
    content_width: int = Field(ge=240, le=2400)
    body_font: Literal["system", "serif", "mono"] = "system"
    heading_font: Literal["system", "serif", "mono"] = "system"
    focus: Hex

    @field_validator("background", "surface", "text", "muted", "accent", "on_accent", "focus")
    @classmethod
    def color(cls, value: str) -> str:
        if len(value) != 7 or value[0] != "#" or not all(c in "0123456789abcdefABCDEF" for c in value[1:]):
            raise ValueError("Use #RRGGBB hex colors only")
        return value.lower()

    @field_validator("fonts")
    @classmethod
    def type_sizes(cls, value):
        if set(value) != set(ROLE_ORDER):
            raise ValueError("Provide every role: caption, body, h3, h2, h1")
        if not all(isfinite(n) and 8 <= n <= 128 for n in value.values()):
            raise ValueError("Font sizes must be between 8 and 128 pixels")
        return value

    @field_validator("spacing", "radius")
    @classmethod
    def scales(cls, value):
        if not all(isfinite(n) and 0 <= n <= 256 for n in value):
            raise ValueError("Scale values must be between 0 and 256 pixels")
        return value


def luminance(h: str) -> float:
    rgb = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    linear = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    return sum(x*y for x, y in zip(linear, (.2126, .7152, .0722)))


def contrast(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + .05) / (low + .05)


def audit(tokens: Tokens, brief: Brief) -> dict:
    tokens = Tokens.model_validate(tokens.model_dump())
    brief = Brief.model_validate(brief.model_dump())
    issues = []
    checks = {k: [] for k in WEIGHTS}
    def check(group, key, good, priority, detail, action):
        checks[group].append(bool(good))
        if not good:
            issues.append(dict(group=group, id=key, priority=priority, evidence=detail, action=action))

    ratios = {}
    for fg, bg in (("text","background"), ("text","surface"), ("muted","background"),
                   ("muted","surface"), ("on_accent","accent"), ("focus","background"),
                   ("focus","surface")):
        ratio = contrast(getattr(tokens,fg), getattr(tokens,bg))
        threshold = 3 if fg == "focus" else 4.5
        key=f"{fg}_on_{bg}"
        ratios[key]=round(ratio, 3)
        check("contrast",key,ratio >= threshold,"high",f"{ratio:.3f}:1; target {threshold}:1",
              f"Adjust {fg} or {bg} to reach {threshold}:1 for the intended role.")

    f = tokens.fonts
    check("type","body_min", f["body"] >= 16,"medium",f"Body {f['body']}px",
          "Use at least 16px body text as a comfortable baseline.")
    check("type","caption_min",f["caption"] >= 12,"medium",f"Caption {f['caption']}px",
          "Keep secondary text at 12px or above; check actual legibility.")
    check("type","role_order",all(a<b for a,b in zip([f[r] for r in ROLE_ORDER[:-1]], [f[r] for r in ROLE_ORDER[1:]])),
          "medium",str({role: f[role] for role in ROLE_ORDER}),"Use a strictly ascending caption/body/h3/h2/h1 scale.")
    check("type","headline_ratio",1.6 <= f["h1"]/f["body"] <= 4.5,"medium",
          f"H1/body={f['h1']/f['body']:.2f}","Use H1 about 1.6–4.5 times body, based on the page purpose.")
    check("type","line_height",1.4 <= tokens.line_height <= 1.8,"medium",
          f"Body line height {tokens.line_height}","Use body line-height around 1.4–1.8.")
    check("type","reading_role", tokens.body_font != "mono","low",f"Body font {tokens.body_font}",
          "Reserve monospaced fonts for code and numeric data; choose system or serif for prose.")
    s=tokens.spacing
    check("spacing","rhythm",all(x%4==0 for x in s),"medium",f"Scale {s}",
          "Adopt a 4px rhythm, with documented exceptions for hairlines.")
    check("spacing","scale_order", s==sorted(set(s)),"medium",f"Scale {s}",
          "Remove duplicate tokens and order the spacing scale.")
    check("spacing","coverage",len({n for n in s if n > 0})>=5 and any(0<n<=4 for n in s) and max(s)>=24,"medium",f"Scale {s}",
          "Include at least five levels covering 4px to 24px or larger.")
    r=tokens.radius
    check("shape","radius_rhythm",r==sorted(set(r)) and 2<=len(r)<=5,"low",f"Radii {r}",
          "Use a small, ascending family of 2–5 radius values.")
    check("shape","radius_range",max(r)<=32,"low",f"Maximum radius {max(r)}",
          "Keep ordinary surfaces below 32px radius; handle pills as explicit exceptions.")
    check("motion","duration",tokens.motion_ms <= 300,"medium",f"Duration {tokens.motion_ms}ms",
          "Keep routine interface transitions within 300ms; reserve longer motion for specific purposes.")
    check("motion","reduced_motion",tokens.reduced_motion or tokens.motion_ms==0,"high","Reduced motion: "+str(tokens.reduced_motion),
          "Respect prefers-reduced-motion and avoid nonessential animation when requested.")
    check("layout","mobile_columns",tokens.mobile_columns <= min(tokens.columns,2),"medium",
          f"Desktop/mobile {tokens.columns}/{tokens.mobile_columns} columns",
          "Use one or two mobile columns, allowing content to reflow.")
    check("layout","container",640<=tokens.content_width<=1600,"low",f"Content width {tokens.content_width}px",
          "Use a bounded desktop container and fluid mobile width.")
    check("layout","density", max(s) >= (24 if brief.density=="compact" else 32 if brief.density=="balanced" else 48),
          "low",f"Spacing maximum {max(s)} for {brief.density} density",
          "Include a larger section-spacing token suited to the selected density.")

    points = {k: round(WEIGHTS[k]*sum(v)/len(v),2) for k,v in checks.items()}
    order = {"high":0,"medium":1,"low":2}
    issues.sort(key=lambda i:(order[i["priority"]], list(WEIGHTS).index(i["group"]), i["id"]))
    return {"rubric_points":points,"rubric_maximum":WEIGHTS.copy(),"score":round(sum(points.values()),2),
            "contrast_ratios":ratios,"actions":issues,
            "limits":"Token-only heuristic. Contrast targets are WCAG reference ratios; this cannot establish WCAG compliance, rendered layout, text wrapping or visual quality."}


PALETTES = {
    "calm": ("#2649b5","#ffffff","#a9c1ff","#172557"),
    "warm": ("#a43e20","#ffffff","#ffb99f","#522013"),
    "bold": ("#6435b6","#ffffff","#d7b5ff","#37175b"),
}


def propose(brief: Brief) -> Tokens:
    brief = Brief.model_validate(brief.model_dump())
    accent, on_accent, dark_accent, dark_on = PALETTES[brief.mood]
    if brief.theme == "dark":
        bg, surface, text, muted, accent, on_accent = "#101828","#1d2939","#f9fafb","#cbd5e1",dark_accent,dark_on
    else:
        bg, surface, text, muted = "#f6f8fb","#ffffff","#17212f","#475569"
    type_scale = {"dashboard": (12,16,20,25,32), "landing": (13,18,24,36,64),
                  "ecommerce": (12,16,21,29,42)}[brief.kind]
    spacing = {"compact":[4,8,12,16,24,32], "balanced":[4,8,12,16,24,32,48,64],
               "airy":[4,8,16,24,32,48,72,96]}[brief.density]
    radii = {"dashboard":[4,8,12], "landing":[4,12,20], "ecommerce":[4,8,16]}[brief.kind]
    return Tokens(background=bg,surface=surface,text=text,muted=muted,accent=accent,on_accent=on_accent,focus=accent,
        fonts=dict(zip(ROLE_ORDER,type_scale)),spacing=spacing,radius=radii,motion_ms=180,
        reduced_motion=True,line_height=1.6,columns={"dashboard":4,"landing":2,"ecommerce":4}[brief.kind],
        mobile_columns=1,content_width={"dashboard":1440,"landing":1200,"ecommerce":1280}[brief.kind],
        heading_font="serif" if brief.mood=="warm" and brief.kind=="landing" else "system")


def css(tokens: Tokens) -> str:
    # Revalidate because nested mutable collections can change after construction.
    tokens = Tokens.model_validate(tokens.model_dump())
    # Only strict-enum and numeric/hex values enter these declarations.
    families={"system":"system-ui, sans-serif","serif":"Georgia, serif","mono":"ui-monospace, monospace"}
    lines=[":root {"]
    for key in ("background","surface","text","muted","accent","on_accent","focus"):
        lines.append(f"  --ps-{key.replace('_','-')}: {getattr(tokens,key)};")
    for key in ROLE_ORDER:
        lines.append(f"  --ps-type-{key}: {tokens.fonts[key] / 16:g}rem;")
    for group, values in (("space",tokens.spacing),("radius",tokens.radius)):
        for i,v in enumerate(values,1):
            lines.append(f"  --ps-{group}-{i}: {v:g}px;")
    lines += [f"  --ps-body-font: {families[tokens.body_font]};",
              f"  --ps-heading-font: {families[tokens.heading_font]};",
              f"  --ps-body-leading: {tokens.line_height:g};",
              f"  --ps-duration: {tokens.motion_ms:g}ms;",
              f"  --ps-content-width: {tokens.content_width}px;",
              f"  --ps-columns: {tokens.columns};",
              f"  --ps-mobile-columns: {tokens.mobile_columns};","}","",
              ".ps-body { font-family: var(--ps-body-font); font-size: var(--ps-type-body); line-height: var(--ps-body-leading); }",
              ".ps-heading { font-family: var(--ps-heading-font); }",
              ".ps-text { color: var(--ps-text); background-color: var(--ps-background); }",
              ".ps-muted { color: var(--ps-muted); }",
              *[f".ps-type-{role} {{ font-size: var(--ps-type-{role}); }}" for role in ROLE_ORDER],
              ".ps-surface {",
              "  color: var(--ps-text);",
              "  background: var(--ps-surface);",
              "  border-radius: var(--ps-radius-1);",
              "  box-shadow: 0 6px 20px rgb(15 23 42 / 0.08);",
              "}",
              ".ps-grid { display: grid; gap: var(--ps-space-1);",
              "  grid-template-columns: repeat(var(--ps-columns), minmax(0, 1fr)); }",
              ".ps-container { max-width: var(--ps-content-width); width: 100%; margin-inline: auto; }",
              ".ps-button { background: var(--ps-accent); color: var(--ps-on-accent);",
              "  transition: box-shadow var(--ps-duration) ease; }",
              ".ps-button:focus-visible { outline: 2px solid var(--ps-focus); outline-offset: 3px; }",
              ".ps-button:hover { box-shadow: 0 3px 12px rgb(15 23 42 / 0.20); }",
              "@media (max-width: 640px) {",
              "  .ps-grid { grid-template-columns: repeat(var(--ps-mobile-columns), minmax(0, 1fr)); }",
              "}",
              "@media (prefers-reduced-motion: reduce) {",
              "  .ps-button { transition: none; animation: none; }",
              "}",""]
    return "\n".join(lines)
