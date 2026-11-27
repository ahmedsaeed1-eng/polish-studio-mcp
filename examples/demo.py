"""Run a deterministic before/after token review without an MCP host."""
from polish_studio.design import Brief, Tokens, audit, propose

brief = Brief(kind="dashboard", mood="calm")
before = propose(brief).model_dump()
before.update(text="#8899aa", spacing=[5, 10, 15], motion_ms=600, reduced_motion=False)
before["fonts"] = {"caption":10,"body":13,"h3":16,"h2":17,"h1":18}
report = audit(Tokens(**before), brief)
print("Before:", report["score"], "/ 100 rubric points")
for item in report["actions"]:
    print(f'{item["priority"]:6} {item["id"]}: {item["action"]}')
print("Proposed:", audit(propose(brief), brief)["score"], "/ 100 rubric points")
