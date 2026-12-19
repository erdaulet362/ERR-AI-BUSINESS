"""ERR Business: deterministic, tenant-scoped agent orchestration."""
SKILLS = {
    "report": "sales-audit",
    "inventory": "stock-audit",
    "quality": "quality-gate",
    "marketing": "draft-marketing",
    "catalog": "catalog-assistance",
}
STEPS = ("report", "inventory", "quality")
def operations(dispatch):
    """Run read-only checks in order; fail closed if any step fails."""
    results = []
    for kind in STEPS:
        result = dispatch(kind)
        if not isinstance(result, str) or not result.strip():
            raise ValueError("Invalid agent result: " + kind)
        results.append(SKILLS[kind] + ": " + result)
    return "\n\n".join(results) + "\n\nАдамның тексеруі қажет. Ақша қозғалысы, жариялау және тапсырыс өзгерту орындалған жоқ."
