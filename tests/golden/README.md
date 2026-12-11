# Golden diagrams

Each directory holds diagrams that deploy on Camunda 7.24.0 with the default configuration and
scenarios (`scenarios/*.scn`) that drive an instance to a named end event or wait point. Run:
`mvn -B -f tests/engine/pom.xml test`. Scenarios never pass `initiator`.

A diagram becomes golden after a person has reviewed it once (opened in Camunda Modeler 7.x,
checked the layout and the business logic). Until then its status is «на просмотре».

| Directory | Source | Scenarios | Reviewed by a person |
|---|---|---|---|
| `01_loan_collaboration` | hand-written valid diagram from the 2026-12-10 review (`good1_collab.bpmn`), base of the mutants | approved, rejected | на просмотре |
| `02_order_patterns` | hand-written valid diagram (`good2_patterns.bpmn`): message wait, boundary timer, compensation, event subprocess | on time, late with compensation, reminder timer, cancel message | на просмотре |
| `03_business_trip_hierarchical` | skill v2.4.0, control input A, no Context7; hierarchical (three collapsed subprocesses) | CFO approves, small budget, manager rejects, CFO rejects | на просмотре |
| `04_supplier_onboarding` | skill v2.4.0, control input B, no Context7; call activity (stub `counterparty_check`), multi-instance | three documents | на просмотре |
| `05_change_management` | skill v2.4.0, control input C, no Context7; hierarchical, error boundaries, non-interrupting timer | standard, emergency with timer, CAB rejects, rollback, rework loop | на просмотре |
| `06_bnpl_update` | skill v2.4.0, update scenario `tests/fixtures/mixed_input/add_nodes` (reuse-ID) | approved, borderline with manual review | на просмотре |
