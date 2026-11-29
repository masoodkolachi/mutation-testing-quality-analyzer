#!/usr/bin/env python3
"""Stand-in for Maven used in tests: mimics 'mvn test' and the PIT goal without any network."""
import os, sys, shutil
from pathlib import Path
args = sys.argv[1:]
fixture = Path(__file__).parent / "mutations_sample.xml"
if os.environ.get("FAKE_MVN_FAIL") and "test" in args:
    print("[ERROR] Tests run: 2, Failures: 1"); sys.exit(1)
pom = Path("pom.xml").read_text()
if any("pitest-maven" in a for a in args):
    assert "pitest-maven" in pom, "plugin was not injected"
    Path("fake_args.txt").write_text("\n".join(args))
    rd = [a.split("=", 1)[1] for a in args if a.startswith("-DreportsDirectory=")][0]
    Path(rd).mkdir(parents=True, exist_ok=True)
    shutil.copy(fixture, Path(rd) / "mutations.xml")
else:
    d = Path("target/surefire-reports"); d.mkdir(parents=True)
    (d / "TEST-com.shop.PricingTest.xml").write_text(
        '<testsuite tests="2"><testcase classname="com.shop.PricingTest" name="memberGetsTwentyPercent()"/>'
        '<testcase classname="com.shop.PricingTest" name="shippingHeavy()"/>'
        '<testcase classname="com.shop.PricingTest" name="neverFails()"/></testsuite>')
sys.exit(0)
