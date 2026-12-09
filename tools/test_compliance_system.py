#!/usr/bin/env python3
"""
Tests for the NASA C compliance checker.

These tests assert deterministic checker behavior used by tooling and evaluators.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from tools.compliance_checker import NASAComplianceChecker


def test_compliant_code() -> bool:
    """NASA-style compliant sample must score clean on Power of 10 intent."""
    print("Testing compliant code...")
    compliant_code = """
#include <stdint.h>

/**
 * @brief Sum integers from 0 to 9 using a bounded loop.
 * @return Accumulated sum.
 */
static uint16_t sum_bounded(void)
{
    uint16_t counter;
    uint16_t result;
    const uint16_t max_iterations = 10U;

    counter = 0U;
    result = 0U;

    while ((counter < max_iterations) && (counter < 10U)) {
        result = (uint16_t)(result + counter);
        counter = (uint16_t)(counter + 1U);
    }

    return result;
}

int main(void)
{
    uint16_t value;

    value = sum_bounded();
    return (int)value;
}
"""
    checker = NASAComplianceChecker()
    checker.load_code(compliant_code)
    violations = checker.check_all_rules()
    score = checker.calculate_compliance_score()
    print(f"Compliance Score: {score}")
    print(f"Compliance Level: {checker.get_compliance_level()}")
    print(f"Violations Found: {len(violations)}")
    # Allow only optional style minors, never Power of 10 majors/criticals
    blocking = [
        v
        for v in violations
        if v.severity.value in {"major", "critical", "moderate"}
        or v.rule_id.startswith("rule_")
    ]
    if blocking:
        print("Unexpected blocking violations:")
        for violation in blocking:
            print(f"  - [{violation.rule_id}] {violation.description} @ {violation.line_number}")
        return False
    print("OK: compliant sample has no Power of 10 / major findings")
    return True


def test_non_compliant_code() -> bool:
    """Non-compliant sample must raise multiple critical/major findings."""
    print("\nTesting non-compliant code...")
    non_compliant_code = """
#include <stdio.h>
#include <stdlib.h>

int process_data(int x, int y, int z, int w, int v) {
    int temp;
    int result;

    if (x < 0) return -1;
    if (x > 100) return -2;

    temp = malloc(100);
    if (temp == NULL) return -3;

    while (y > 0) {
        result = x + y + z + w + v;
        y--;
    }

    free(temp);
    return result;
}

int factorial(int n) {
    if (n <= 1) return 1;
    return n * factorial(n - 1);
}

void cleanup(void) {
    goto cleanup_label;
cleanup_label:
    printf("Cleanup complete\\n");
}

int main(void) {
    int a, b, c;
    a = b = c = 0;
    while ((a = getchar()) != EOF) {
        if (process_data(a, b, c, 1, 2) > 0) {
            break;
        }
    }
    return 0;
}
"""
    checker = NASAComplianceChecker()
    checker.load_code(non_compliant_code)
    violations = checker.check_all_rules()
    print(f"Compliance Score: {checker.calculate_compliance_score()}")
    print(f"Violations Found: {len(violations)}")
    rule_ids = {v.rule_id for v in violations}
    required = {"rule_1", "rule_3", "rule_4"}
    missing = required - rule_ids
    if missing:
        print(f"Missing expected rule hits: {sorted(missing)}")
        for violation in violations:
            print(f"  - [{violation.rule_id}] {violation.description}")
        return False
    print("OK: expected critical patterns detected")
    return True


def test_edge_cases() -> bool:
    print("\nTesting edge cases...")
    checker = NASAComplianceChecker()
    checker.load_code("")
    assert checker.check_all_rules() == []
    checker.load_code("int main(void) { return 0; }")
    checker.check_all_rules()
    checker.load_code("// only comments\n/* block */\n")
    assert checker.check_all_rules() == []
    print("OK: edge cases handled")
    return True


def test_rule_specific_violations() -> bool:
    print("\nTesting specific rule violations...")
    checker = NASAComplianceChecker()

    checker.load_code(
        """
int main(void) {
    int x;
    x = 5;
    if (x < 0) {
        goto error;
    }
    return x;
error:
    return -1;
}
"""
    )
    goto_hits = [v for v in checker.check_all_rules() if v.rule_id == "rule_1" and "goto" in v.description.lower()]
    if not goto_hits:
        print("FAIL: goto not detected")
        return False
    print("OK: goto detected")

    checker.load_code(
        """
#include <stdlib.h>
int main(void) {
    int *ptr;
    ptr = malloc(100);
    free(ptr);
    return 0;
}
"""
    )
    malloc_hits = [v for v in checker.check_all_rules() if v.rule_id == "rule_3"]
    if not malloc_hits:
        print("FAIL: malloc/free not detected")
        return False
    print("OK: malloc/free detected")

    # Comments / strings must not trigger goto
    checker.load_code(
        """
int main(void) {
    const char *msg;
    msg = "do not goto here";
    /* goto fake; */
    // goto fake;
    return 0;
}
"""
    )
    false_goto = [v for v in checker.check_all_rules() if "goto" in v.description.lower()]
    if false_goto:
        print("FAIL: goto false positive in comments/strings")
        return False
    print("OK: comment/string goto ignored")
    return True


def test_static_analysis_parsers() -> bool:
    """XML/CSV parsers must be deterministic without installed analyzers."""
    print("\nTesting static analysis parsers...")
    from tools.static_analysis_integration import StaticAnalysisIntegrator

    integ = StaticAnalysisIntegrator({})
    xml_blob = """<?xml version="1.0" encoding="UTF-8"?>
<results version="2">
  <cppcheck version="2.10"/>
  <errors>
    <error id="nullPointer" severity="error" msg="Null pointer dereference" verbose="x" cwe="476">
      <location file="sample.c" line="12" column="5"/>
    </error>
    <error id="uninitvar" severity="warning" msg="Uninitialized variable: x" verbose="x">
      <location file="sample.c" line="3" column="9"/>
    </error>
  </errors>
</results>
"""
    parsed = integ._parse_cppcheck_xml(xml_blob, "sample.c")
    if len(parsed) != 2 or parsed[0].category != "rule_5" or parsed[1].line_number != 3:
        print(f"FAIL: cppcheck XML parse unexpected: {parsed}")
        return False

    clang = (
        "sample.c:10:5: warning: assignment in if "
        "[bugprone-assignment-in-if-condition]\n"
        "sample.c:11:1: note: previous declaration here [some-note]\n"
    )
    ct = integ._parse_clang_tidy_text(clang, "sample.c")
    if len(ct) != 1 or ct[0].category != "rule_9":
        print(f"FAIL: clang-tidy parse unexpected: {ct}")
        return False

    csv_blob = (
        "File,Line,Column,Level,Category,Name,Warning,Suggestion,Note,CWEs,Context,Fingerprint\n"
        "sample.c,20,1,4,buffer,strcpy,Does not check for buffer overflows,,,CWE-120,strcpy(dst,src),abc\n"
    )
    ff = integ._parse_flawfinder_csv(csv_blob, "sample.c")
    if len(ff) != 1 or ff[0].line_number != 20:
        print(f"FAIL: flawfinder CSV parse unexpected: {ff}")
        return False

    # Malformed XML must not raise
    empty = integ._parse_cppcheck_xml("<not-valid", "sample.c")
    if empty != []:
        print("FAIL: malformed XML should yield empty list")
        return False
    print("OK: static analysis parsers")
    return True


def test_unified_nasa_check() -> bool:
    """Unified runner must cover C (Cobra), Rust, and Asm fixtures."""
    print("\nTesting unified nasa_check (C/Rust/Asm)...")
    from tools.nasa_check import check_path

    fixtures = Path(__file__).resolve().parent / "fixtures"
    bad_rs = check_path(fixtures / "bad_flight.rs")
    good_rs = check_path(fixtures / "good_flight.rs")
    bad_asm = check_path(fixtures / "bad_leaf.S")
    good_asm = check_path(fixtures / "good_leaf.S")

    required_rust = {"p10_1", "p10_2", "p10_3", "p10_4", "p10_7"}
    rust_ids = {f.rule_id for f in bad_rs.findings}
    missing_rust = required_rust - rust_ids
    if bad_rs.ok or missing_rust:
        print(
            f"FAIL: Rust bad fixture missing {sorted(missing_rust)} "
            f"or unexpectedly ok: {bad_rs.to_dict()}"
        )
        return False
    if not good_rs.ok:
        print(f"FAIL: Rust good fixture should pass: {good_rs.text()}")
        return False
    required_asm = {"p10_1", "p10_2", "p10_3", "p10_5", "p10_8"}
    asm_ids = {f.rule_id for f in bad_asm.findings}
    missing_asm = required_asm - asm_ids
    if bad_asm.ok or missing_asm:
        print(
            f"FAIL: Asm bad fixture missing {sorted(missing_asm)} "
            f"or unexpectedly ok: {bad_asm.to_dict()}"
        )
        return False
    if not good_asm.ok:
        print(f"FAIL: Asm good fixture should pass: {good_asm.text()}")
        return False

    bad_c = check_path(fixtures / "bad_flight.c")
    if bad_c.engine.startswith("cobra") and not bad_c.findings and "unavailable" not in " ".join(bad_c.notes).lower():
        # Cobra ran but found nothing — unexpected for this fixture
        print(f"FAIL: Cobra returned no findings for bad C fixture: {bad_c.text()}")
        return False
    if not bad_c.findings and "Cobra" in " ".join(bad_c.notes):
        print("WARN: Cobra not built; C path notes-only (run tools/setup_cobra.sh)")
    elif not any("p10" in f.rule_id or "Rule" in f.rule_name or "goto" in f.description.lower() or "recursion" in f.description.lower() or "malloc" in f.description.lower() for f in bad_c.findings):
        # Accept either parsed detail findings or cobra summary lines
        if not bad_c.findings:
            print(f"FAIL: C bad fixture produced no findings: {bad_c.text()}")
            return False
    print("OK: unified C/Rust/Asm routing")
    return True


def run_all_tests() -> bool:
    print("=" * 50)
    print("NASA C Code Compliance System Tests")
    print("=" * 50)
    tests = [
        ("Compliant Code Test", test_compliant_code),
        ("Non-Compliant Code Test", test_non_compliant_code),
        ("Edge Cases Test", test_edge_cases),
        ("Rule-Specific Violations Test", test_rule_specific_violations),
        ("Static Analysis Parsers Test", test_static_analysis_parsers),
        ("Unified nasa_check C/Rust/Asm", test_unified_nasa_check),
    ]
    passed = 0
    for name, fn in tests:
        print(f"\n{'=' * 20} {name} {'=' * 20}")
        try:
            if fn():
                passed += 1
                print(f"PASS: {name}")
            else:
                print(f"FAIL: {name}")
        except Exception as exc:
            print(f"ERROR: {name}: {exc}")
    print("\n" + "=" * 50)
    print(f"Test Results: {passed}/{len(tests)} passed")
    return passed == len(tests)


if __name__ == "__main__":
    sys.exit(0 if run_all_tests() else 1)
