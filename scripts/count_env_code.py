"""Environment-specific code size (10/28): code lines (no blank, comment or docstring lines) of the rule ledgers and of
the CEM v0.5 environment adapters, to quantify the porting cost. Prints a markdown table."""
import ast
import io
import json
import sys
import tokenize
from pathlib import Path

S = Path("/workspace/src/ctm")


def code_lines(path: Path, names=None):
    """Code lines of the top-level definitions/assignments named in `names` (all of the module if None)."""
    src = path.read_text()
    tree = ast.parse(src)
    doc = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and node.body and \
                isinstance(node.body[0], ast.Expr) and isinstance(getattr(node.body[0], "value", None), ast.Constant) \
                and isinstance(node.body[0].value.value, str):
            doc.update(range(node.body[0].lineno, node.body[0].end_lineno + 1))
    code = set()
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type not in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT,
                            tokenize.ENDMARKER):
            code.update(range(tok.start[0], tok.end[0] + 1))
    keep = set()
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        nm = getattr(node, "name", None) or (node.targets[0].id if isinstance(node, ast.Assign)
                                             and isinstance(node.targets[0], ast.Name) else None)
        if names is None or nm in names:
            keep.update(range(node.lineno, node.end_lineno + 1))
    return len((code & keep) - doc)


ALF_RULE = {
    S / "memory/ctm_lite.py": {"_LOC_ACT", "_ON_LIST", "_IN_LIST", "_TAKE", "_PUT", "_PREP", "_USE", "_PAST", "_GO_TO",
                               "_WHERE", "_NEEDS_R", "_NEEDS_HELD", "failure_cause", "infer_task_type", "_etype",
                               "_Ledger"},
    S / "eval/metrics.py": {"parse_target_receptacle"},
    S / "causal/oracle_alfworld.py": {"parse_target_types", "_is_search_fail", "_E", "_VALID_CMD", "is_valid_command",
                                      "revealed_objects"},
}
TC_RULE = {S / "memory/ctm_textcraft.py": {"TCLedger"}, S / "causal/tc_rules.py": None}
ADAPT_ALF = {S / "causal/cem_adapters.py": {"ALFWorldAdapter"},
             S / "causal/oracle_alfworld.py": {"_E", "_VALID_CMD", "is_valid_command"}}  # + the grammar it imports
ADAPT_TC = {S / "causal/cem_adapters.py": {"TextCraftAdapter"},
            S / "causal/tc_rules.py": {"FAIL_RULES", "CAUSE_TEXT", "GET", "CRAFT", "is_failure", "failure_cause"}}
SHARED = {S / "causal/cem.py": {"CEMLedger", "CEMLedgerV3", "CEMLedgerV4", "CEMLedgerV5", "parse_delta", "ledger_json",
                                "user_msg", "_fmt_steps", "Delta", "Effect", "Failure", "Sighting"}}


def total(spec):
    return sum(code_lines(p, n) for p, n in spec.items())


def main():
    fs = {"ALFWorld": "/workspace/configs/cem_fewshot.json", "TextCraft": "/workspace/configs/tc_cem_fewshot.json"}
    nex = {k: len(json.load(open(v))["examples"]) for k, v in fs.items()}
    rows = [("Rule ledger, ALFWorld (_Ledger + ALFWorld regexes/causes + oracle helpers it uses)", total(ALF_RULE)),
            ("Rule ledger, TextCraft (TCLedger + tc_rules)", total(TC_RULE)),
            ("CEM v0.5 adapter, ALFWorld (grammar, veto, state tracking, cause vocabulary; incl. the grammar regex it imports)", total(ADAPT_ALF)),
            ("CEM v0.5 adapter, TextCraft (incl. the grammar and failure-message vocabulary it imports from tc_rules)", total(ADAPT_TC)),
            ("CEM core shared by all environments (prompts excluded; v0.1-v0.5 ledger classes, schema, parsing)", total(SHARED))]
    out = ["| component | code lines |", "|---|---|"] + [f"| {a} | {b} |" for a, b in rows]
    out.append(f"\nCEM few-shot examples per environment (data, not code): ALFWorld {nex['ALFWorld']}, TextCraft {nex['TextCraft']}.")
    print("\n".join(out))


if __name__ == "__main__":
    main()
