import unittest
from pydantic import ValidationError
from polish_studio.design import Brief, Tokens, audit, contrast, propose, css


class DesignTests(unittest.TestCase):
    def test_reference_contrast(self):
        self.assertAlmostEqual(contrast("#000000", "#ffffff"), 21)
        self.assertAlmostEqual(contrast("#777777", "#ffffff"), 4.478, places=3)
        self.assertEqual(contrast("#112233", "#112233"), 1)

    def test_all_preset_combinations(self):
        for kind in ("dashboard", "landing", "ecommerce"):
            for density in ("compact", "balanced", "airy"):
                for mood in ("calm", "warm", "bold"):
                    for theme in ("light", "dark"):
                        brief = Brief(kind=kind,density=density,mood=mood,theme=theme)
                        token = propose(brief)
                        report = audit(token, brief)
                        self.assertEqual(report["score"], 100, (brief,report))
                        self.assertEqual(report["actions"], [])
                        self.assertEqual(report,audit(token,brief))

    def test_prioritized_evidence(self):
        brief=Brief()
        data=propose(brief).model_dump()
        data.update(text="#eeeeee", spacing=[3,7,7], reduced_motion=False,motion_ms=900,mobile_columns=4)
        report=audit(Tokens(**data),brief)
        ids={x["id"] for x in report["actions"]}
        self.assertTrue({"text_on_background","rhythm","scale_order","reduced_motion","duration","mobile_columns"}<=ids)
        self.assertLess(report["score"],100)
        self.assertEqual(report["actions"][0]["priority"],"high")

    def test_reject_unsafe_css_and_nonfinite_numbers(self):
        data=propose(Brief()).model_dump()
        for invalid in ({"accent":"#333;url(https://example.org)"},{"heading_font":"url(x)"},
                        {"spacing":[float("nan")]},{"fonts":{"body":16}},{"content_width":99999},
                        {"notes":"unexpected"}):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValidationError):
                    Tokens(**(data|invalid))

    def test_css_responsive_and_motion(self):
        style=css(propose(Brief(theme="dark")))
        self.assertIn("--ps-background: #101828",style)
        self.assertIn("--ps-type-body: 1rem",style)
        self.assertIn("@media (prefers-reduced-motion: reduce)",style)
        self.assertIn("@media (max-width: 640px)",style)
        self.assertIn(":focus-visible",style)
        self.assertNotIn("url(",style)

    def test_scale_coverage_and_report_isolation(self):
        brief = Brief()
        tokens = propose(brief)
        tokens.spacing = [0, 8, 8, 8, 24]
        tokens.radius = [8]
        report = audit(tokens, brief)
        self.assertTrue({"coverage", "radius_rhythm"} <= {i["id"] for i in report["actions"]})
        report["rubric_maximum"]["contrast"] = -1
        self.assertEqual(audit(propose(brief), brief)["score"], 100)

    def test_revalidate_mutated_collections(self):
        tokens = propose(Brief())
        tokens.spacing.append(float("nan"))
        with self.assertRaises(ValidationError):
            css(tokens)
        with self.assertRaises(ValidationError):
            audit(tokens, Brief())

    def test_css_exposes_audited_roles_as_opt_in_classes(self):
        style = css(propose(Brief()))
        self.assertIn(".ps-text { color: var(--ps-text); background-color: var(--ps-background); }", style)
        self.assertIn(".ps-muted { color: var(--ps-muted); }", style)
        for role in ("caption", "body", "h3", "h2", "h1"):
            self.assertIn(f".ps-type-{role} {{ font-size: var(--ps-type-{role}); }}", style)
