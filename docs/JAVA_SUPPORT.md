# Java support: how it works and how to check it

1. Copy the project to a temp folder (original untouched).
2. Use its pom.xml, or generate one for plain src/test layouts. Add the PIT plugin (and the JUnit 5 adapter when needed) to the copy.
3. Run `mvn test` as the baseline. If it fails, stop: mutation results would mean nothing.
4. Run `org.pitest:pitest-maven:mutationCoverage` with XML output.
5. Convert mutations.xml into Mutant objects (KILLED -> killed, SURVIVED/NO_COVERAGE -> survived, TIMED_OUT/MEMORY_ERROR -> timeout, others -> error).
6. Shared scoring and dashboard produce the report.

Why PIT: it mutates bytecode, so no Java parser is needed, and it is the standard tool. Our added value is the common score, per-function weak spots, test-effectiveness list, improvement hints and one dashboard for both languages.

First real check on a machine with internet:
    cd mtqa
    python -m mutation_analyzer run --project sample_java_project --source src/main/java --tests src/test/java --out java_report
Expect 3 or more survivors in Pricing.java (the sample tests are deliberately thin).
