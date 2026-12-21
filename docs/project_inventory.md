# SOVEREIGN CORE repository index

For changes since this snapshot, see the [integration guide](end_to_end_pipeline.md), [Insight client](../app/insight_client.py) and [integration tests](../tests/test_gateway_integrations.py).

Companion to the [runtime walkthrough](project_analysis.md) for commit `581b95f`. This index covers all 374 tracked paths outside `node_modules/`. The 685 vendored files belong to the npm dependency tree. They are grouped by package in the [lockfile](../package-lock.json).

Jump to [production modules](#production-modules), [other Python modules](#other-python-modules), [tests](#tests), [support programs](#support-programs), [configuration and data](#configuration-and-data), [written material](#written-material) or [generated files](#generated-files).

Symbol links point to definitions at this revision. Imports show direct local `from` imports, including conditional and type-only references. A reference alone does not imply an active call. Coverage is statement coverage from the isolated 470-case run. Manual API checks and explicitly selected extra tests are excluded.

## Production modules

The gateway loads these modules from `app.main`. Some also contain helpers that only scripts or tests use.

| Module | Covered | Local imports | Top-level definitions |
|---|---|---|---|
| [app/aiaic_rules.py](../app/aiaic_rules.py) | 100% | `app.enforcement_schemas` | [`calculate_aiaic_signal`](../app/aiaic_rules.py#L22) |
| [app/c4s_rules.py](../app/c4s_rules.py) | 100% | `app.enforcement_schemas` | [`calculate_c4s_signal`](../app/c4s_rules.py#L22) |
| [app/contract_enforcement.py](../app/contract_enforcement.py) | 83% | — | [`ContractViolation`](../app/contract_enforcement.py#L18), [`validate_input_contract`](../app/contract_enforcement.py#L25), [`validate_output_contract`](../app/contract_enforcement.py#L84), [`enforce_contracts`](../app/contract_enforcement.py#L183) |
| [app/enforcement_schemas.py](../app/enforcement_schemas.py) | 99% | — | [`SourceSystem`](../app/enforcement_schemas.py#L21), [`SarathiDecision`](../app/enforcement_schemas.py#L38), [`EnforcementDecision`](../app/enforcement_schemas.py#L47), [`ContextSignal`](../app/enforcement_schemas.py#L66), [`DGICEpistemicStateInput`](../app/enforcement_schemas.py#L100), [`KSMLInput`](../app/enforcement_schemas.py#L145), [`EvaluateActionRequest`](../app/enforcement_schemas.py#L180), [`SarathiEvaluateResponse`](../app/enforcement_schemas.py#L222), [`ExecuteActionRequest`](../app/enforcement_schemas.py#L266), [`ExecuteActionResponse`](../app/enforcement_schemas.py#L284) |
| [app/execution_controller.py](../app/execution_controller.py) | 67% | — | [`execute_action`](../app/execution_controller.py#L5), [`block_execution`](../app/execution_controller.py#L15) |
| [app/insightbridge_rules.py](../app/insightbridge_rules.py) | 100% | `app.enforcement_schemas` | [`calculate_weighted_signal`](../app/insightbridge_rules.py#L44) |
| [app/jwt_auth.py](../app/jwt_auth.py) | 58% | — | [`int_to_base64url`](../app/jwt_auth.py#L32), [`get_jwks`](../app/jwt_auth.py#L37), [`mint_bridge_jwt`](../app/jwt_auth.py#L61) |
| [app/layer0_intelligence.py](../app/layer0_intelligence.py) | 93% | `app.aiaic_rules`, `app.c4s_rules`, `app.enforcement_schemas`, `app.insightbridge_rules`, `app.layer3_dgic`, `app.marine_rules` | [`IntelligencePayload`](../app/layer0_intelligence.py#L127), [`error_response`](../app/layer0_intelligence.py#L135), [`analyze_text`](../app/layer0_intelligence.py#L157), [`aggregate_context_signals`](../app/layer0_intelligence.py#L285), [`compute_intelligence`](../app/layer0_intelligence.py#L305) |
| [app/layer1_sarathi.py](../app/layer1_sarathi.py) | 100% | `app.enforcement_schemas` | [`compute_trace_hash`](../app/layer1_sarathi.py#L52), [`SarathiEnforcementToken`](../app/layer1_sarathi.py#L91), [`SarathiTokenMintError`](../app/layer1_sarathi.py#L114), [`mint_enforcement_token`](../app/layer1_sarathi.py#L126), [`SarathiHardBlockError`](../app/layer1_sarathi.py#L188), [`validate_enforcement_token`](../app/layer1_sarathi.py#L203), [`enforce_token`](../app/layer1_sarathi.py#L296) |
| [app/layer2_5_keshav_client.py](../app/layer2_5_keshav_client.py) | 85% | — | [`analyze_with_keshav`](../app/layer2_5_keshav_client.py#L8) |
| [app/layer3_dgic.py](../app/layer3_dgic.py) | 86% | `app.layer6_insightbridge` | [`EpistemicState`](../app/layer3_dgic.py#L71), [`DGICPayload`](../app/layer3_dgic.py#L91), [`DGICInput`](../app/layer3_dgic.py#L97), [`DGICAdapterResult`](../app/layer3_dgic.py#L113), [`DGICContractViolation`](../app/layer3_dgic.py#L140), [`build_evidence_hash`](../app/layer3_dgic.py#L152), [`compute_envelope_hash`](../app/layer3_dgic.py#L157), [`validate_dgic_input`](../app/layer3_dgic.py#L166), [`adapt_dgic`](../app/layer3_dgic.py#L244), [`apply_dgic_modifiers`](../app/layer3_dgic.py#L334), [`_score_to_category`](../app/layer3_dgic.py#L408), [`EntropyBoundary`](../app/layer3_dgic.py#L455), [`classify_entropy_boundary`](../app/layer3_dgic.py#L473), [`DGICSnapshot`](../app/layer3_dgic.py#L494), [`_compute_snapshot_hash`](../app/layer3_dgic.py#L514), [`DGICSnapshotError`](../app/layer3_dgic.py#L544), [`ingest_dgic_snapshot`](../app/layer3_dgic.py#L552), [`verify_snapshot_integrity`](../app/layer3_dgic.py#L648), [`snapshot_to_dict`](../app/layer3_dgic.py#L696), [`CollapseState`](../app/layer3_dgic.py#L750), [`DGICEnforcementEnvelope`](../app/layer3_dgic.py#L776), [`_derive_collapse_state`](../app/layer3_dgic.py#L810), [`_compute_signal_lineage`](../app/layer3_dgic.py#L830), [`wrap_in_dgic_envelope`](../app/layer3_dgic.py#L851), [`evaluate_external_dgic`](../app/layer3_dgic.py#L894) |
| [app/layer4_core.py](../app/layer4_core.py) | 63% | `app.enforcement_schemas`, `app.execution_controller`, `app.layer1_sarathi`, `app.layer3_dgic`, `app.layer5_bucket`, `app.layer6_insightbridge`, `app.rajya_validation_engine` | [`MandalaInvocationResult`](../app/layer4_core.py#L20), [`execute_core_mandala`](../app/layer4_core.py#L28), [`CoreAdapterValidationError`](../app/layer4_core.py#L194), [`CoreEnforcementPayload`](../app/layer4_core.py#L201), [`process_for_core`](../app/layer4_core.py#L224), [`payload_to_dict`](../app/layer4_core.py#L285) |
| [app/layer4_enforcement.py](../app/layer4_enforcement.py) | 74% | — | [`EnforcementHardFailure`](../app/layer4_enforcement.py#L40), [`enforce`](../app/layer4_enforcement.py#L63) |
| [app/layer5_bucket.py](../app/layer5_bucket.py) | 75% | `app.enforcement_schemas`, `app.layer0_intelligence`, `app.layer1_sarathi`, `app.layer3_dgic` | [`_sync_latest_parent_hash`](../app/layer5_bucket.py#L37), [`compute_artifact_hash`](../app/layer5_bucket.py#L57), [`write_execution_record`](../app/layer5_bucket.py#L72), [`write_bucket_entry`](../app/layer5_bucket.py#L199), [`get_bucket_entries`](../app/layer5_bucket.py#L228), [`get_bucket_entry`](../app/layer5_bucket.py#L244), [`_replay_evaluate_action`](../app/layer5_bucket.py#L275), [`ReplayResult`](../app/layer5_bucket.py#L373), [`verify_execution`](../app/layer5_bucket.py#L386), [`verify_bucket_entry`](../app/layer5_bucket.py#L402), [`verify_all`](../app/layer5_bucket.py#L506), [`verify_by_trace_hash`](../app/layer5_bucket.py#L521) |
| [app/layer6_insightbridge.py](../app/layer6_insightbridge.py) | 80% | `app.layer0_intelligence`, `app.layer3_dgic` | [`SignalType`](../app/layer6_insightbridge.py#L50), [`UnifiedSignal`](../app/layer6_insightbridge.py#L68), [`ScoredUnifiedSignal`](../app/layer6_insightbridge.py#L80), [`AggregatedUnifiedSignal`](../app/layer6_insightbridge.py#L99), [`validate_unified_signals`](../app/layer6_insightbridge.py#L125), [`_score_unified_signal`](../app/layer6_insightbridge.py#L155), [`_compute_unified_aggregation_hash`](../app/layer6_insightbridge.py#L197), [`aggregate_unified_signals`](../app/layer6_insightbridge.py#L223), [`ScoredSignal`](../app/layer6_insightbridge.py#L433), [`AggregatedSignal`](../app/layer6_insightbridge.py#L464), [`AggregationContractViolation`](../app/layer6_insightbridge.py#L504), [`validate_aggregation_inputs`](../app/layer6_insightbridge.py#L535), [`_score_single_signal`](../app/layer6_insightbridge.py#L589), [`_compute_aggregation_hash`](../app/layer6_insightbridge.py#L621), [`_weighted_mean`](../app/layer6_insightbridge.py#L641), [`_apply_contradiction_penalty`](../app/layer6_insightbridge.py#L657), [`_aggregate_confidence`](../app/layer6_insightbridge.py#L690), [`_score_to_category`](../app/layer6_insightbridge.py#L709), [`aggregate_signals`](../app/layer6_insightbridge.py#L723), [`map_to_insightbridge_contract`](../app/layer6_insightbridge.py#L881), [`InsightBridgeTelemetryEvent`](../app/layer6_insightbridge.py#L980), [`EmittedEnforcementTelemetry`](../app/layer6_insightbridge.py#L1007), [`_compute_telemetry_signal_id`](../app/layer6_insightbridge.py#L1023), [`emit_telemetry_event`](../app/layer6_insightbridge.py#L1036), [`emit_telemetry_dict`](../app/layer6_insightbridge.py#L1072), [`emit_enforcement_telemetry`](../app/layer6_insightbridge.py#L1081), [`register_signal_source`](../app/layer6_insightbridge.py#L1175), [`unregister_signal_source`](../app/layer6_insightbridge.py#L1197), [`record_signal`](../app/layer6_insightbridge.py#L1210), [`get_context_signals`](../app/layer6_insightbridge.py#L1252), [`clear_signals`](../app/layer6_insightbridge.py#L1321), [`get_registered_sources`](../app/layer6_insightbridge.py#L1343) |
| [app/layer7_cet_validator.py](../app/layer7_cet_validator.py) | 74% | — | [`validate_with_cet`](../app/layer7_cet_validator.py#L10) |
| [app/main.py](../app/main.py) | 42% | `app.contract_enforcement`, `app.enforcement_schemas`, `app.jwt_auth`, `app.layer0_intelligence`, `app.layer1_sarathi`, `app.layer3_dgic`, `app.layer4_core`, `app.layer5_bucket`, `app.layer6_insightbridge`, `app.niyantran_streamer`, `app.observability`, `app.rajya_validation_engine`, `app.schemas`, `app.sutradhara_control_plane`, `app.unified_schemas` | [`analyze`](../app/main.py#L41), [`dgic_ingest`](../app/main.py#L98), [`aggregate_endpoint`](../app/main.py#L111), [`aggregate_unified_endpoint`](../app/main.py#L132), [`rajya_validate_endpoint`](../app/main.py#L185), [`SutradharaInvokeRequest`](../app/main.py#L209), [`sutradhara_invoke`](../app/main.py#L220), [`bucket_list_entries`](../app/main.py#L275), [`bucket_replay_entry`](../app/main.py#L283), [`bucket_replay_all`](../app/main.py#L294), [`health_check`](../app/main.py#L306), [`SarathiTokenInput`](../app/main.py#L321), [`EnforceRequest`](../app/main.py#L328), [`api_sarathi_enforce`](../app/main.py#L335), [`jwks_endpoint`](../app/main.py#L361), [`api_validate_token`](../app/main.py#L366), [`niyantran_traces`](../app/main.py#L392), [`control_panel`](../app/main.py#L396) |
| [app/marine_rules.py](../app/marine_rules.py) | 100% | `app.enforcement_schemas` | [`calculate_marine_signal`](../app/marine_rules.py#L22) |
| [app/niyantran_streamer.py](../app/niyantran_streamer.py) | 86% | — | [`record_canonical_state`](../app/niyantran_streamer.py#L12), [`get_recent_traces`](../app/niyantran_streamer.py#L20) |
| [app/observability.py](../app/observability.py) | 95% | — | [`JsonFormatter`](../app/observability.py#L5), [`setup_json_logging`](../app/observability.py#L31) |
| [app/rajya_validation_engine.py](../app/rajya_validation_engine.py) | 90% | — | [`RajyaValidationResult`](../app/rajya_validation_engine.py#L47), [`RajyaRejection`](../app/rajya_validation_engine.py#L58), [`consume`](../app/rajya_validation_engine.py#L68), [`validate_execution_request`](../app/rajya_validation_engine.py#L97) |
| [app/schemas.py](../app/schemas.py) | 100% | — | [`InputSchema`](../app/schemas.py#L4), [`ErrorSchema`](../app/schemas.py#L7), [`SafetyMetadata`](../app/schemas.py#L11), [`OutputSchema`](../app/schemas.py#L16), [`DGICIngestRequest`](../app/schemas.py#L25), [`AggregateRequest`](../app/schemas.py#L29), [`RajyaValidationRequest`](../app/schemas.py#L32) |
| [app/sutradhara_control_plane.py](../app/sutradhara_control_plane.py) | 82% | `app.enforcement_schemas`, `app.layer0_intelligence`, `app.layer1_sarathi`, `app.layer2_5_keshav_client`, `app.layer3_dgic`, `app.layer4_core`, `app.layer4_enforcement`, `app.layer6_insightbridge`, `app.layer7_cet_validator`, `app.niyantran_streamer`, `app.rajya_validation_engine` | [`AgentVerificationError`](../app/sutradhara_control_plane.py#L51), [`ControlPlaneHardFailure`](../app/sutradhara_control_plane.py#L54), [`verify_agent_capabilities`](../app/sutradhara_control_plane.py#L75), [`provision_execution_id`](../app/sutradhara_control_plane.py#L84), [`verify_agent`](../app/sutradhara_control_plane.py#L87), [`_derive_decision_from_intelligence`](../app/sutradhara_control_plane.py#L95), [`_invoke_mandala_internal`](../app/sutradhara_control_plane.py#L124), [`invoke_mandala`](../app/sutradhara_control_plane.py#L364), [`invoke_agent`](../app/sutradhara_control_plane.py#L410) |
| [app/unified_schemas.py](../app/unified_schemas.py) | 100% | `app.layer6_insightbridge` | [`UnifiedSignalInput`](../app/unified_schemas.py#L5), [`UnifiedAggregateRequest`](../app/unified_schemas.py#L12) |

## Other Python modules

Separate review API, feedback library, learning utilities and local mock. No route mounts these applications on the gateway.

| Module | Covered | Local imports | Top-level definitions |
|---|---|---|---|
| [api/production.py](../api/production.py) | 100% | `security.middleware`, `task_selector.review_orchestrator` | [`ReviewRequest`](../api/production.py#L9), [`ReviewResponse`](../api/production.py#L14), [`submit_review`](../api/production.py#L21) |
| [evaluation_engine/rule_engine.py](../evaluation_engine/rule_engine.py) | 100% | — | [`evaluate_rules`](../evaluation_engine/rule_engine.py#L5) |
| [feedback/feedback_event.py](../feedback/feedback_event.py) | 100% | — | [`FeedbackEvent`](../feedback/feedback_event.py#L6) |
| [feedback/feedback_ingestion.py](../feedback/feedback_ingestion.py) | 0% | `feedback.feedback_event` | [`ingest_feedback`](../feedback/feedback_ingestion.py#L5) |
| [feedback/learning_history.py](../feedback/learning_history.py) | 91% | `feedback.feedback_event` | [`LearningHistory`](../feedback/learning_history.py#L5) |
| [integrations/local_llm_client.py](../integrations/local_llm_client.py) | 100% | — | [`LocalLLMClient`](../integrations/local_llm_client.py#L3) |
| [mock_bucket_service.py](../mock_bucket_service.py) | — | — | [`ArtifactRequest`](../mock_bucket_service.py#L11), [`record_artifact`](../mock_bucket_service.py#L21), [`get_artifacts`](../mock_bucket_service.py#L26), [`get_artifact`](../mock_bucket_service.py#L30) |
| [policy_engine/learning_loop.py](../policy_engine/learning_loop.py) | 100% | `policy_engine.policy_update`, `policy_engine.reward_model` | [`learning_step`](../policy_engine/learning_loop.py#L5) |
| [policy_engine/policy_state.py](../policy_engine/policy_state.py) | 100% | — | [`PolicyState`](../policy_engine/policy_state.py#L6) |
| [policy_engine/policy_update.py](../policy_engine/policy_update.py) | 100% | `policy_engine.policy_state` | [`update_policy`](../policy_engine/policy_update.py#L18) |
| [policy_engine/reward_model.py](../policy_engine/reward_model.py) | 60% | — | [`calculate_reward`](../policy_engine/reward_model.py#L1) |
| [security/middleware.py](../security/middleware.py) | 100% | — | [`ErrorBoundaryMiddleware`](../security/middleware.py#L8) |
| [task_selector/review_orchestrator.py](../task_selector/review_orchestrator.py) | 100% | `evaluation_engine.rule_engine`, `integrations.local_llm_client` | [`orchestrate_review`](../task_selector/review_orchestrator.py#L5) |

## Tests

Cases are collected pytest items per file, including parametrization. A dash indicates an auxiliary program or a module outside default discovery. One case failed in `test_rajya_failure_cases.py`. Both nonstandard files ending in `_tests.py` passed separately.

| Test or harness | Cases | Local imports |
|---|---|---|
| [tests/ambiguity_propagation_tests/test_ambiguity_discipline.py](../tests/ambiguity_propagation_tests/test_ambiguity_discipline.py) | 3 | `app.layer3_dgic` |
| [tests/enforcement_abuse_tests/test_authority_misuse.py](../tests/enforcement_abuse_tests/test_authority_misuse.py) | 5 | `app.layer0_intelligence` |
| [tests/enforcement_abuse_tests/test_caching_misuse.py](../tests/enforcement_abuse_tests/test_caching_misuse.py) | 6 | `app.layer0_intelligence` |
| [tests/enforcement_abuse_tests/test_combination_misuse.py](../tests/enforcement_abuse_tests/test_combination_misuse.py) | 6 | `app.layer0_intelligence` |
| [tests/enforcement_abuse_tests/test_fail_closed.py](../tests/enforcement_abuse_tests/test_fail_closed.py) | 7 | `app.layer0_intelligence` |
| [tests/enforcement_abuse_tests/test_repeatability_abuse.py](../tests/enforcement_abuse_tests/test_repeatability_abuse.py) | 7 | `app.layer0_intelligence` |
| [tests/forbidden_usage_tests.py](../tests/forbidden_usage_tests.py) | — | `app.layer0_intelligence` |
| [tests/forbidden_usage_tests/test_context_rejection.py](../tests/forbidden_usage_tests/test_context_rejection.py) | 3 | `app.contract_enforcement` |
| [tests/forbidden_usage_tests/test_role_rejection.py](../tests/forbidden_usage_tests/test_role_rejection.py) | 5 | `app.contract_enforcement` |
| [tests/illegal_score_path_tests.py](../tests/illegal_score_path_tests.py) | — | `app.layer0_intelligence` |
| [tests/integration/broken_engine.py](../tests/integration/broken_engine.py) | — | — |
| [tests/integration/run_detection_demo.py](../tests/integration/run_detection_demo.py) | — | `app.layer0_intelligence`, `broken_engine` |
| [tests/integration/sim_escalation_harness.py](../tests/integration/sim_escalation_harness.py) | — | `app.contract_enforcement`, `app.layer0_intelligence` |
| [tests/integration/test_error_boundaries.py](../tests/integration/test_error_boundaries.py) | 3 | `api.production` |
| [tests/integration/test_escalation_chains.py](../tests/integration/test_escalation_chains.py) | 15 | `app.contract_enforcement`, `app.layer0_intelligence` |
| [tests/integration/test_field_injection.py](../tests/integration/test_field_injection.py) | 15 | `app.contract_enforcement` |
| [tests/integration/test_output_mutation.py](../tests/integration/test_output_mutation.py) | 11 | `app.contract_enforcement`, `app.layer0_intelligence` |
| [tests/integration/test_role_escalation.py](../tests/integration/test_role_escalation.py) | 12 | `app.contract_enforcement` |
| [tests/integration/test_schema_smuggling.py](../tests/integration/test_schema_smuggling.py) | 14 | `app.contract_enforcement` |
| [tests/profile_concurrency_latency.py](../tests/profile_concurrency_latency.py) | — | `app.layer0_intelligence` |
| [tests/profile_latency.py](../tests/profile_latency.py) | — | `app.layer0_intelligence` |
| [tests/sim_resource_guard.py](../tests/sim_resource_guard.py) | — | `app.layer0_intelligence` |
| [tests/simulation/run_all_sims.py](../tests/simulation/run_all_sims.py) | — | `rate_simulation_tests` |
| [tests/simulation/sim_burst_flood.py](../tests/simulation/sim_burst_flood.py) | — | `app.layer0_intelligence` |
| [tests/simulation/sim_bursty_traffic.py](../tests/simulation/sim_bursty_traffic.py) | — | `app.layer0_intelligence` |
| [tests/simulation/sim_sustained_load.py](../tests/simulation/sim_sustained_load.py) | — | `app.layer0_intelligence` |
| [tests/simulation/token_bucket.py](../tests/simulation/token_bucket.py) | — | — |
| [tests/stress_test_concurrency.py](../tests/stress_test_concurrency.py) | — | `app.layer0_intelligence` |
| [tests/stress_test_determinism.py](../tests/stress_test_determinism.py) | — | `app.layer0_intelligence` |
| [tests/test_abuse_matrix.py](../tests/test_abuse_matrix.py) | 4 | `app.layer0_intelligence` |
| [tests/test_aggregation_replay.py](../tests/test_aggregation_replay.py) | 5 | `app.layer3_dgic`, `app.layer6_insightbridge` |
| [tests/test_bucket_ledger.py](../tests/test_bucket_ledger.py) | 6 | `app.layer5_bucket` |
| [tests/test_chaos_harness.py](../tests/test_chaos_harness.py) | 4 | `chaos_harness` |
| [tests/test_conflicting_signals.py](../tests/test_conflicting_signals.py) | 7 | `app.layer3_dgic`, `app.layer6_insightbridge` |
| [tests/test_contract_enforcement.py](../tests/test_contract_enforcement.py) | 23 | `app.contract_enforcement`, `app.layer0_intelligence` |
| [tests/test_contradictory_feedback.py](../tests/test_contradictory_feedback.py) | 1 | `policy_engine.learning_loop`, `policy_engine.policy_state` |
| [tests/test_core_execution_gate.py](../tests/test_core_execution_gate.py) | 9 | `app.enforcement_schemas`, `app.layer3_dgic`, `app.sutradhara_control_plane` |
| [tests/test_deterministic_signal_replay.py](../tests/test_deterministic_signal_replay.py) | 7 | `app.layer3_dgic`, `app.layer6_insightbridge` |
| [tests/test_dgic_adapter.py](../tests/test_dgic_adapter.py) | 44 | `app.layer0_intelligence`, `app.layer3_dgic` |
| [tests/test_dgic_enforcement_bridge.py](../tests/test_dgic_enforcement_bridge.py) | 6 | `app.layer3_dgic`, `app.layer6_insightbridge` |
| [tests/test_dgic_replay.py](../tests/test_dgic_replay.py) | 2 | `app.layer0_intelligence`, `app.layer3_dgic` |
| [tests/test_dgic_snapshot_consumer.py](../tests/test_dgic_snapshot_consumer.py) | 10 | `app.layer3_dgic` |
| [tests/test_enforcement_boundary.py](../tests/test_enforcement_boundary.py) | 4 | `app.contract_enforcement`, `app.layer0_intelligence` |
| [tests/test_enforcement_gate.py](../tests/test_enforcement_gate.py) | 27 | `app.enforcement_schemas`, `app.layer0_intelligence`, `app.layer1_sarathi`, `app.layer3_dgic`, `app.layer5_bucket`, `app.sutradhara_control_plane` |
| [tests/test_engine.py](../tests/test_engine.py) | 11 | `app.layer0_intelligence` |
| [tests/test_execution_id_and_determinism.py](../tests/test_execution_id_and_determinism.py) | 13 | `app.enforcement_schemas`, `app.layer1_sarathi`, `app.layer3_dgic`, `app.layer5_bucket`, `app.rajya_validation_engine`, `app.sutradhara_control_plane` |
| [tests/test_exhaustive_boundaries.py](../tests/test_exhaustive_boundaries.py) | 17 | `app.layer0_intelligence` |
| [tests/test_failure_escalation.py](../tests/test_failure_escalation.py) | 4 | `app.contract_enforcement`, `app.layer0_intelligence`, `app.main`, `app.schemas` |
| [tests/test_insightbridge_rules.py](../tests/test_insightbridge_rules.py) | 6 | `app.enforcement_schemas`, `app.insightbridge_rules` |
| [tests/test_insightbridge_telemetry.py](../tests/test_insightbridge_telemetry.py) | 4 | `app.layer3_dgic`, `app.layer6_insightbridge` |
| [tests/test_learning_history.py](../tests/test_learning_history.py) | 1 | `feedback.feedback_event`, `feedback.learning_history` |
| [tests/test_log_replay.py](../tests/test_log_replay.py) | 1 | `app.layer0_intelligence`, `app.observability` |
| [tests/test_misuse.py](../tests/test_misuse.py) | 4 | `app.contract_enforcement`, `app.layer0_intelligence` |
| [tests/test_noisy_feedback.py](../tests/test_noisy_feedback.py) | 1 | `policy_engine.learning_loop`, `policy_engine.policy_state` |
| [tests/test_policy_learning.py](../tests/test_policy_learning.py) | 1 | `policy_engine.learning_loop`, `policy_engine.policy_state` |
| [tests/test_rajya_failure_cases.py](../tests/test_rajya_failure_cases.py) | 12 | `app.enforcement_schemas`, `app.layer3_dgic`, `app.rajya_validation_engine`, `app.sutradhara_control_plane` |
| [tests/test_rajya_validation_engine.py](../tests/test_rajya_validation_engine.py) | 23 | `app.rajya_validation_engine` |
| [tests/test_rate_limiting.py](../tests/test_rate_limiting.py) | 2 | `app.layer0_intelligence` |
| [tests/test_repeatability.py](../tests/test_repeatability.py) | 8 | `app.layer0_intelligence` |
| [tests/test_replay_verifier.py](../tests/test_replay_verifier.py) | 2 | `app.enforcement_schemas`, `app.layer3_dgic`, `app.layer5_bucket` |
| [tests/test_resource_limits.py](../tests/test_resource_limits.py) | 3 | `app.layer0_intelligence` |
| [tests/test_resource_stress.py](../tests/test_resource_stress.py) | 3 | `app.layer0_intelligence` |
| [tests/test_sarathi_enforcement_gate.py](../tests/test_sarathi_enforcement_gate.py) | 22 | `app.layer1_sarathi` |
| [tests/test_signal_aggregation.py](../tests/test_signal_aggregation.py) | 9 | `app.layer3_dgic`, `app.layer6_insightbridge` |
| [tests/test_signal_aggregator.py](../tests/test_signal_aggregator.py) | 4 | `app.layer3_dgic`, `app.layer6_insightbridge` |
| [tests/test_source_adapters.py](../tests/test_source_adapters.py) | 14 | `app.aiaic_rules`, `app.c4s_rules`, `app.enforcement_schemas`, `app.layer0_intelligence`, `app.marine_rules` |
| [tests/test_stress_limits.py](../tests/test_stress_limits.py) | 25 | `app.layer0_intelligence` |
| [tests/test_sutradhara_control_plane.py](../tests/test_sutradhara_control_plane.py) | 4 | `app.enforcement_schemas`, `app.sutradhara_control_plane` |
| [tests/test_system_guarantees.py](../tests/test_system_guarantees.py) | 3 | `app.layer0_intelligence` |
| [tests/true_cross_process_replay.py](../tests/true_cross_process_replay.py) | — | — |
| [tests/unit/test_rule_engine.py](../tests/unit/test_rule_engine.py) | 2 | `evaluation_engine.rule_engine`, `task_selector.review_orchestrator` |

## Support programs

Inspect these programs before running them. Several send real requests, create reports or rewrite source files.

| Path | Function | Local imports |
|---|---|---|
| [demo_pipeline.py](../demo_pipeline.py) | Narrates milestones, then sends one HTTP invocation to localhost. | — |
| [run_backend.py](../run_backend.py) | Overrides six remote service URLs and launches the Windows venv. | — |
| [scratch/append_review.py](../scratch/append_review.py) | Appends a fixed Parikshak assessment to a review document. | — |
| [scratch/patch_main.py](../scratch/patch_main.py) | Edits routes in a hard-coded checkout. | — |
| [scratch/patch_sutradhara.py](../scratch/patch_sutradhara.py) | Rewrites control plane trace handling in a hard-coded checkout. | — |
| [scratch/test_req.py](../scratch/test_req.py) | One-off external request with fixed inputs. | — |
| [scratch/test_req2.py](../scratch/test_req2.py) | Variant external request with a generated ID. | — |
| [scratch/update_bucket.py](../scratch/update_bucket.py) | Rewrites Bucket references across files. | — |
| [scripts/core_execution_proof.py](../scripts/core_execution_proof.py) | Legacy execution demo with patches for former Core symbols. | `app.enforcement_schemas`, `app.sutradhara_control_plane`, `tests.test_core_execution_gate` |
| [scripts/plug_and_play_consumer.py](../scripts/plug_and_play_consumer.py) | Health, simulated registration, invocation and replay over HTTP. | — |
| [scripts/prove_full_convergence.py](../scripts/prove_full_convergence.py) | Invokes KSML and writes a convergence narrative. | `app.enforcement_schemas`, `app.sutradhara_control_plane` |
| [scripts/prove_hardening.py](../scripts/prove_hardening.py) | Simulates selected faults and queries replay results. | `app.enforcement_schemas`, `app.layer4_enforcement`, `app.layer5_bucket`, `app.sutradhara_control_plane` |
| [scripts/prove_runtime_convergence.py](../scripts/prove_runtime_convergence.py) | Runs RAJYA and local DGIC-to-gate scenarios. | `app.layer0_intelligence`, `app.layer3_dgic`, `app.layer4_enforcement`, `app.rajya_validation_engine`, `app.sutradhara_control_plane` |
| [scripts/refactor.py](../scripts/refactor.py) | Generates and overwrites Layer 0 source. | — |
| [scripts/tantra_consumer.py](../scripts/tantra_consumer.py) | Submits a sample to SUTRADHARA_API_URL or localhost. | — |
| [scripts/verify_deployment.py](../scripts/verify_deployment.py) | Checks four HTTP status codes against a configurable base URL. | — |
| [start_project.py](../start_project.py) | Starts Uvicorn with reload, polls health and opens the panel. | — |
| [test_deployed_dgic_pipeline.py](../test_deployed_dgic_pipeline.py) | Contacts deployed DGIC and submits an invocation through TestClient. | `app.main` |
| [test_live_bucket_storage.py](../test_live_bucket_storage.py) | Attempts real writes through the Bucket adapter. | `app.layer5_bucket` |
| [tools/chaos_harness.py](../tools/chaos_harness.py) | Exercises malformed input, entropy, threads and synthetic ledger changes. | `app.layer0_intelligence`, `app.layer3_dgic`, `app.layer6_insightbridge` |
| [tools/cli_worker.py](../tools/cli_worker.py) | Reads a JSON batch on standard input for process replay. | `app.layer3_dgic`, `app.layer6_insightbridge` |
| [tools/concurrency_stress.py](../tools/concurrency_stress.py) | Measures scoring throughput and latency with worker threads. | `app.layer0_intelligence` |
| [tools/cross_process_replay.py](../tools/cross_process_replay.py) | Generates fixed batches and aggregation replay reports. | `app.layer3_dgic`, `app.layer6_insightbridge` |
| [tools/cross_process_test.py](../tools/cross_process_test.py) | Intended process pool comparison. Indentation error blocks parsing. | Parse error at line 78 |
| [tools/determinism-harness/verify_determinism.py](../tools/determinism-harness/verify_determinism.py) | Repeated scoring and result hashing with a report. | `app.layer0_intelligence` |
| [tools/ecosystem_simulation.py](../tools/ecosystem_simulation.py) | Runs local determinism, contamination and resource checks. | `app.layer0_intelligence`, `app.layer3_dgic`, `app.layer6_insightbridge`, `mock_insightbridge_consumer` |
| [tools/ecosystem_simulation_harness.py](../tools/ecosystem_simulation_harness.py) | Simulates the multi-stage consumer pipeline and emits reports. | `app.layer0_intelligence`, `app.layer3_dgic`, `app.layer6_insightbridge`, `mock_insightbridge_consumer` |
| [tools/error-propagation-proof.py](../tools/error-propagation-proof.py) | Checks engine and contract error shapes. | `app.contract_enforcement`, `app.layer0_intelligence` |
| [tools/integration_harness/mock_host.py](../tools/integration_harness/mock_host.py) | Illustrates a host consuming a signal through a separate policy layer. | `app.layer0_intelligence` |
| [tools/mock_enforcement_adapter.py](../tools/mock_enforcement_adapter.py) | Models downstream recommendations outside the gateway. | `app.layer0_intelligence` |
| [tools/mock_insightbridge_consumer.py](../tools/mock_insightbridge_consumer.py) | Validates simulated v4 payloads using jsonschema. | `app.layer0_intelligence`, `app.layer3_dgic`, `app.layer6_insightbridge` |
| [tools/regex_attack_profile.py](../tools/regex_attack_profile.py) | Profiles keyword patterns and produces a report. | `app.layer0_intelligence` |
| [tools/replay_harness.py](../tools/replay_harness.py) | Computes semantic score hashes and writes a ledger and report. | `app.layer0_intelligence` |
| [tools/resource_boundary_analysis.py](../tools/resource_boundary_analysis.py) | Profiles resource consumption on selected inputs. | `app.layer0_intelligence` |
| [tools/stress_test.py](../tools/stress_test.py) | Standalone repeated text scoring workload. | `app.layer0_intelligence` |
| [tools/thread_safety_proof.py](../tools/thread_safety_proof.py) | Checks concurrent scoring and scans an outdated engine path. | `app.layer0_intelligence` |
| [tools/trace-lineage-demo.py](../tools/trace-lineage-demo.py) | Captures and compares per-request logs. | `app.layer0_intelligence`, `app.observability` |
| [tools/update_chaos_harness.py](../tools/update_chaos_harness.py) | Rewrites chaos harness source. | — |
| [tools/validate_determinism.py](../tools/validate_determinism.py) | Records repeated scoring checks in a log. | `app.layer0_intelligence` |
| [tools/verify_part_a.py](../tools/verify_part_a.py) | Checks safety metadata, contracts and high-risk scoring. | `app.contract_enforcement`, `app.layer0_intelligence` |
| [validate_production.py](../validate_production.py) | Runs mixed live and mocked scenarios and writes a Phase 3 report. | `app.enforcement_schemas`, `app.layer5_bucket`, `app.sutradhara_control_plane` |
| [verify_apis.py](../verify_apis.py) | Exercises gateway routes in process, including remote-capable paths. | `app.main` |

## Configuration and data

Reports and saved logs describe individual runs. No startup hook restores these records.

| Path | Role |
|---|---|
| [.dockerignore](../.dockerignore) | Container context exclusions, including ui/. |
| [.github/workflows/cicd.yml](../.github/workflows/cicd.yml) | Build, deploy, release history and rollback workflow. |
| [.gitignore](../.gitignore) | Git exclusions for virtual environments, local config and generated files. |
| [Dockerfile](../Dockerfile) | Multi-stage Python 3.11 gateway image. |
| [SOVEREIGN_CORE_PRODUCT_CONTEXT.json](../SOVEREIGN_CORE_PRODUCT_CONTEXT.json) | Machine-readable architecture summary with 12 catalog entries. |
| [SOVEREIGN_CORE_PRODUCT_CONTEXT.txt](../SOVEREIGN_CORE_PRODUCT_CONTEXT.txt) | Narrative product summary. |
| [core_execution_proof.txt](../core_execution_proof.txt) | Empty file. |
| [core_execution_proof_clean.txt](../core_execution_proof_clean.txt) | Older execution scenario output. |
| [data/artifacts/artifact_index.json](../data/artifacts/artifact_index.json) | Empty artifact index. |
| [data/artifacts/artifact_log.jsonl](../data/artifacts/artifact_log.jsonl) | Empty local log. |
| [data/artifacts/chain_state.json](../data/artifacts/chain_state.json) | Zero-count local chain state. |
| [data/enforcement_bucket.jsonl](../data/enforcement_bucket.jsonl) | 47 legacy flat records. Current Bucket calls use an external service. |
| [demo_output.txt](../demo_output.txt) | Earlier ALLOW transcript. |
| [demo_output_v2.txt](../demo_output_v2.txt) | Later DENY transcript with an HTTP 500. |
| [determinism_benchmark_report.json](../determinism_benchmark_report.json) | Historical 1,000-iteration benchmark. |
| [docker-compose.production.template.yml](../docker-compose.production.template.yml) | Image tag template compiled by CI. |
| [docker-compose.yml](../docker-compose.yml) | Local build and host port mapping. |
| [docs/architecture/enforcement_output_contract_v4.json](../docs/architecture/enforcement_output_contract_v4.json) | Strict v4 schema for the base InsightBridge response. |
| [docs/artifacts/aggregation_replay_ledger.json](../docs/artifacts/aggregation_replay_ledger.json) | Historical 10,000-run aggregation record. |
| [docs/artifacts/chaos_fails.json](../docs/artifacts/chaos_fails.json) | Four historical cases marked undetected in the saved fixture. |
| [docs/artifacts/concurrency_benchmark.json](../docs/artifacts/concurrency_benchmark.json) | 500-request concurrency result. |
| [docs/artifacts/concurrency_benchmark_report.json](../docs/artifacts/concurrency_benchmark_report.json) | Separate 1,000-request run marked WARNING. |
| [docs/artifacts/determinism_benchmark_report.json](../docs/artifacts/determinism_benchmark_report.json) | Historical 1,000-iteration benchmark. |
| [docs/artifacts/rate_simulation_log.json](../docs/artifacts/rate_simulation_log.json) | Simulation output for rate limits. |
| [docs/artifacts/replay_ledger.json](../docs/artifacts/replay_ledger.json) | 15 cases with 10,000 iterations each. |
| [docs/artifacts/resource_boundary_report.json](../docs/artifacts/resource_boundary_report.json) | Historical profiling results. |
| [docs/artifacts/resource_guard_report.json](../docs/artifacts/resource_guard_report.json) | Memory and simulated rate checks. |
| [execution_traces.txt](../execution_traces.txt) | Saved execution scenario output. |
| [failure_evidence.txt](../failure_evidence.txt) | Saved failure handling output. |
| [full_convergence_logs.txt](../full_convergence_logs.txt) | Captured convergence run. |
| [health.json](../health.json) | Empty file. No JSON object. |
| [logs.txt](../logs.txt) | Captured application and dependency logs. |
| [package-lock.json](../package-lock.json) | npm dependency resolution. |
| [package.json](../package.json) | One npm dependency. No build or start script. |
| [payload_samples.json](../payload_samples.json) | Three standalone RAJYA request examples. |
| [plug_and_play_output.txt](../plug_and_play_output.txt) | Consumer transcript with ABSTAIN and 404. |
| [prove_output.txt](../prove_output.txt) | Saved proof run output. |
| [render.yaml](../render.yaml) | Alternative Python 3.11 deployment. |
| [requirements-dev.txt](../requirements-dev.txt) | Includes main requirements and a conflicting pytest pin. |
| [requirements.txt](../requirements.txt) | Runtime dependencies and test packages. |
| [scripts/start.sh](../scripts/start.sh) | Container entrypoint for Uvicorn. |
| [ui/control_panel.html](../ui/control_panel.html) | Self-contained gateway dashboard. |
| [ui/index.html](../ui/index.html) | Standalone scoring form. |
| [ui/script.js](../ui/script.js) | Browser caller for loopback port 8000. |
| [ui/style.css](../ui/style.css) | Standalone scoring form presentation. |

## Written material

Document titles identify their subject. Labels such as "final" and "proof" come from the files. See the [analysis](project_analysis.md) for verified behavior.

### Repository root

- [AUDIT_REPORT_CARD.md](../AUDIT_REPORT_CARD.md) — Project Audit & Report Card — Sovereign Core (RAJYA Validation Engine)
- [CODE_PACKET.md](../CODE_PACKET.md) — Parikshak Code Packet
- [CORE_EXECUTION_API_INTEGRATION.md](../CORE_EXECUTION_API_INTEGRATION.md) — Core Execution (Layer 4) API Integration Guide
- [DGIC_RAJYA_RUNTIME_PROOF.md](../DGIC_RAJYA_RUNTIME_PROOF.md) — DGIC -> RAJYA RUNTIME PROOF
- [HANDOVER.md](../HANDOVER.md) — Sovereign Core — Final Handover
- [LIVE_ECOSYSTEM_PROOF.md](../LIVE_ECOSYSTEM_PROOF.md) — Live Ecosystem Integration Proof
- [NIYANTRAN_INTEGRATION_CONTRACT.md](../NIYANTRAN_INTEGRATION_CONTRACT.md) — NIYANTRAN KENDRA — SOVEREIGN CORE INTEGRATION CONTRACT
- [RAJYA_AUTHORITY_BOUNDARY_VALIDATION.md](../RAJYA_AUTHORITY_BOUNDARY_VALIDATION.md) — RAJYA Authority Boundary Validation
- [RAJYA_SYSTEM_IDENTITY.md](../RAJYA_SYSTEM_IDENTITY.md) — RAJYA Validation Engine — System Identity & Architectural Registry
- [RAJYA_VALIDATE_API_INTEGRATION.md](../RAJYA_VALIDATE_API_INTEGRATION.md) — Rajya Governance & Enforcement Validation Engine API
- [README.md](../README.md) — Text Risk Scoring Service
- [REVIEW_PACKET.md](../REVIEW_PACKET.md) — BHIV Sovereign Core — Final Canonical Review Packet
- [RUNTIME_CONVERGENCE_AUDIT.md](../RUNTIME_CONVERGENCE_AUDIT.md) — BHIV Ecosystem — Full Runtime Convergence Audit
- [aggregation_replay_proof.md](../aggregation_replay_proof.md) — Aggregation Replay Proof
- [chaos_concurrency_report.md](../chaos_concurrency_report.md) — Chaos Concurrency Report
- [dgic_integration_replay_proof.md](../dgic_integration_replay_proof.md) — DGIC Integration Replay Proof
- [entropy_corruption_report.md](../entropy_corruption_report.md) — Entropy Corruption Report
- [ledger_tamper_proof.md](../ledger_tamper_proof.md) — Ledger Tamper Detection Proof
- [malformed_signal_proof.md](../malformed_signal_proof.md) — Malformed Signal Survival Proof

### docs

- [docs/DEPLOYMENT_GUIDE.md](../docs/DEPLOYMENT_GUIDE.md) — Rajya (Sovereign Core) — Production VM Deployment Guide
- [docs/ECOSYSTEM_ALIGNMENT_AUDIT.md](../docs/ECOSYSTEM_ALIGNMENT_AUDIT.md) — Ecosystem Alignment Audit (BCAB & BCAES Compliance)
- [docs/PLUG_AND_PLAY_PROOF.md](../docs/PLUG_AND_PLAY_PROOF.md) — Plug-and-Play Constitutional Runtime Proof
- [docs/RUNTIME_IDENTITY_CARDS.md](../docs/RUNTIME_IDENTITY_CARDS.md) — Constitutional Runtime Identity Cards
- [docs/abuse-matrix.md](../docs/abuse-matrix.md) — Abuse Matrix — Edge Case Validation
- [docs/abuse_test_matrix.md](../docs/abuse_test_matrix.md) — Abuse Test Matrix
- [docs/adversarial-input-taxonomy.md](../docs/adversarial-input-taxonomy.md) — Adversarial Input Taxonomy – Text Risk Scoring Service
- [docs/aggregation-discipline.md](../docs/aggregation-discipline.md) — Aggregation Discipline
- [docs/api_integration_guide.md](../docs/api_integration_guide.md) — BHIV Enforcement Gateway - API Integration Guide
- [docs/authority-boundaries-final.md](../docs/authority-boundaries-final.md) — Authority Boundaries — FINAL DECLARATION
- [docs/authority-boundaries.md](../docs/authority-boundaries.md) — Authority Boundaries - Text Risk Scoring Service
- [docs/authority-derivation-proof.md](../docs/authority-derivation-proof.md) — Authority Derivation Proof
- [docs/complete-failure-taxonomy.md](../docs/complete-failure-taxonomy.md) — Complete Failure Taxonomy
- [docs/concurrency_benchmark.md](../docs/concurrency_benchmark.md) — Concurrency Benchmark Report
- [docs/confidence-model.md](../docs/confidence-model.md) — Confidence Model – Text Risk Scoring Service
- [docs/contradiction_scaling_model.md](../docs/contradiction_scaling_model.md) — Contradiction Scaling Model
- [docs/cross_process_aggregation_report.md](../docs/cross_process_aggregation_report.md) — Cross-Process Aggregation Report
- [docs/cross_process_report.md](../docs/cross_process_report.md) — Cross-Process Determinism Report
- [docs/decision-semantics.md](../docs/decision-semantics.md) — Decision Semantics - Text Risk Scoring Service
- [docs/downstream-interpretation-guard.md](../docs/downstream-interpretation-guard.md) — Downstream Interpretation Guard
- [docs/end_to_end_pipeline.md](../docs/end_to_end_pipeline.md) — End-to-End Pipeline Demonstration
- [docs/epistemic_enforcement_matrix.md](../docs/epistemic_enforcement_matrix.md) — Epistemic Enforcement Behavior Matrix
- [docs/escalation-simulation-report.md](../docs/escalation-simulation-report.md) — Escalation Simulation Report
- [docs/explainable-policy.md](../docs/explainable-policy.md) — Explainable Policy Updates
- [docs/fail-mode-matrix.md](../docs/fail-mode-matrix.md) — Fail-Mode Matrix
- [docs/fail_closed_mapping.md](../docs/fail_closed_mapping.md) — Fail-Closed Mapping Proof
- [docs/failure-bounds.md](../docs/failure-bounds.md) — Failure Bounds – Text Risk Scoring Service
- [docs/failure-taxonomy.md](../docs/failure-taxonomy.md) — Failure Taxonomy – Text Risk Scoring Service (FINAL)
- [docs/failure-tier-model-v2.md](../docs/failure-tier-model-v2.md) — Failure Tier Model v2
- [docs/failure-tier-model.md](../docs/failure-tier-model.md) — Failure Tier Model
- [docs/final-gap-analysis.md](../docs/final-gap-analysis.md) — Final Gap Analysis - Review Feedback Resolution
- [docs/forbidden-state-matrix.md](../docs/forbidden-state-matrix.md) — Forbidden State Matrix
- [docs/forbidden-usage.md](../docs/forbidden-usage.md) — Forbidden Usage Matrix
- [docs/full_pipeline_resource_report.md](../docs/full_pipeline_resource_report.md) — Full Pipeline Resource Stability Report
- [docs/insightbridge_simulation_report.md](../docs/insightbridge_simulation_report.md) — InsightBridge Integration Simulation Report
- [docs/integration-readiness.md](../docs/integration-readiness.md) — Integration Readiness — DEPLOYMENT GREEN
- [docs/invalid-input-matrix.md](../docs/invalid-input-matrix.md) — Invalid Input Matrix - Text Risk Scoring Service
- [docs/learning-history.md](../docs/learning-history.md) — Learning History – Deterministic Policy Engine
- [docs/learning-loop.md](../docs/learning-loop.md) — Deterministic Learning Loop
- [docs/lifecycle-discipline.md](../docs/lifecycle-discipline.md) — Lifecycle Discipline
- [docs/logging-schema-v1.md](../docs/logging-schema-v1.md) — Logging Schema v1 — Frozen Specification
- [docs/misuse-guide.md](../docs/misuse-guide.md) — Misuse & Adversarial Resistance Guide
- [docs/misuse-matrix-v2.md](../docs/misuse-matrix-v2.md) — Misuse Scenario Matrix v2
- [docs/misuse-matrix.md](../docs/misuse-matrix.md) — Misuse Detection Matrix
- [docs/misuse-proof-demo.md](../docs/misuse-proof-demo.md) — Misuse Proof Demo
- [docs/misuse-scenarios.md](../docs/misuse-scenarios.md) — Misuse Scenarios — Text Risk Scoring Service
- [docs/misuse_scenario_matrix.md](../docs/misuse_scenario_matrix.md) — Misuse Scenario Matrix — Formal Contract Enforcement
- [docs/non-authority-layer.md](../docs/non-authority-layer.md) — Non-Authority Layer Definition
- [docs/observability-final.md](../docs/observability-final.md) — Observability & Audit — FINAL
- [docs/observability-v2.md](../docs/observability-v2.md) — Observability Specification v2
- [docs/observability.md](../docs/observability.md) — Observability – Text Risk Scoring Service
- [docs/policy-schema.md](../docs/policy-schema.md) — Policy Schema – Deterministic Policy Learning Engine
- [docs/rate_simulation_report.md](../docs/rate_simulation_report.md) — Rate Simulation Report
- [docs/regex_attack_profile.md](../docs/regex_attack_profile.md) — Regex Attack Profile
- [docs/replay-proof.md](../docs/replay-proof.md) — Replay Proof — Mathematical Reconstruction from Logs
- [docs/resource-boundary-model.md](../docs/resource-boundary-model.md) — Resource Boundary Model
- [docs/resource-guard.md](../docs/resource-guard.md) — Resource Guard — Limits & Constraints
- [docs/reward-signals.md](../docs/reward-signals.md) — Reward Signals – Deterministic Policy Learning Engine
- [docs/rule-resolution-matrix.md](../docs/rule-resolution-matrix.md) — Rule Resolution Matrix
- [docs/simulated-escalation.md](../docs/simulated-escalation.md) — Simulated Escalation Pipeline
- [docs/stability-constraints.md](../docs/stability-constraints.md) — Stability Constraints – Deterministic Policy Learning Engine
- [docs/state-definition.md](../docs/state-definition.md) — State Definition – Deterministic Policy Learning Engine
- [docs/stress-results.md](../docs/stress-results.md) — Stress Test Results – Text Risk Scoring Service
- [docs/system-guarantees-v2.md](../docs/system-guarantees-v2.md) — System Guarantees v2 (CONSOLIDATED)
- [docs/system-guarantees-v3.md](../docs/system-guarantees-v3.md) — System Guarantees (v3)
- [docs/system-guarantees.md](../docs/system-guarantees.md) — System Guarantees – Text Risk Scoring Service (FINAL)
- [docs/trace-lineage-demo.md](../docs/trace-lineage-demo.md) — Trace Lineage Demo

### docs/architecture

- [docs/architecture/MULTI_SIGNAL_AGGREGATOR_ARCHITECTURE.md](../docs/architecture/MULTI_SIGNAL_AGGREGATOR_ARCHITECTURE.md) — Multi-Signal Aggregator Architecture
- [docs/architecture/SYSTEM_INTEGRATION_GUIDE.md](../docs/architecture/SYSTEM_INTEGRATION_GUIDE.md) — System Integration Guide
- [docs/architecture/multi_signal_algebra.md](../docs/architecture/multi_signal_algebra.md) — Multi-Signal Aggregation Algebra
- [docs/architecture/signal_aggregation_schema.md](../docs/architecture/signal_aggregation_schema.md) — Unified Signal Schema for Aggregation

### docs/contracts

- [docs/contracts/contract-sealing-complete.md](../docs/contracts/contract-sealing-complete.md) — Contract Sealing + Boundary Absolutes - COMPLETED
- [docs/contracts/contracts-v2.md](../docs/contracts/contracts-v2.md) — API Contract v2 (SEALED)
- [docs/contracts/contracts-v3.md](../docs/contracts/contracts-v3.md) — API Contract v3 (FROZEN — Integration Release)
- [docs/contracts/contracts.md](../docs/contracts/contracts.md) — Contracts - Text Risk Scoring Service (FINAL & SEALED)
- [docs/contracts/dgic_integration_contract.md](../docs/contracts/dgic_integration_contract.md) — DGIC Integration Contract
- [docs/contracts/execution-boundary-contract.md](../docs/contracts/execution-boundary-contract.md) — Execution Boundary Contract
- [docs/contracts/explicit-inform-contract.md](../docs/contracts/explicit-inform-contract.md) — Explicit Inform-Only Contract
- [docs/contracts/invariants-v2.md](../docs/contracts/invariants-v2.md) — Invariants v2 — Final Revalidation
- [docs/contracts/scoring-invariants.md](../docs/contracts/scoring-invariants.md) — Scoring Algebra & Invariants
- [docs/contracts/semantic_hash_spec.md](../docs/contracts/semantic_hash_spec.md) — Semantic Hash Specification
- [docs/contracts/trace_chain_spec.md](../docs/contracts/trace_chain_spec.md) — Enforcement Signal Traceability Specification

### docs/guides

- [docs/guides/FINAL-HANDOVER-INTEGRATION.md](../docs/guides/FINAL-HANDOVER-INTEGRATION.md) — FINAL HANDOVER — Ecosystem Integration
- [docs/guides/FINAL-HANDOVER-PHASE-4.md](../docs/guides/FINAL-HANDOVER-PHASE-4.md) — FINAL HANDOVER — Phase 4
- [docs/guides/FINAL_HANDOVER_ENFORCEMENT_PHASE.md](../docs/guides/FINAL_HANDOVER_ENFORCEMENT_PHASE.md) — FINAL HANDOVER — Enforcement Phase (Phase 2)
- [docs/guides/HANDOVER.md](../docs/guides/HANDOVER.md) — FINAL HANDOVER — Text Risk Scoring Service
- [docs/guides/RELEASE_NOTES.md](../docs/guides/RELEASE_NOTES.md) — Release Notes — v1.0.0-integration
- [docs/guides/REVIEW_RESPONSE.md](../docs/guides/REVIEW_RESPONSE.md) — Review Response - Completeness Improvements
- [docs/guides/REVIEW_RESPONSE_API_INTEGRATION.md](../docs/guides/REVIEW_RESPONSE_API_INTEGRATION.md) — REVIEW RESPONSE — BHIV System Integration API
- [docs/guides/RUN_GUIDE.md](../docs/guides/RUN_GUIDE.md) — Text Risk Scoring Service — COMPLETE RUN GUIDE
- [docs/guides/enforcement-consumption-guide-v2.md](../docs/guides/enforcement-consumption-guide-v2.md) — Enforcement Consumption Guide v2
- [docs/guides/enforcement-consumption-guide.md](../docs/guides/enforcement-consumption-guide.md) — Enforcement Consumption Guide
- [docs/guides/review-feedback-resolution.md](../docs/guides/review-feedback-resolution.md) — Review Feedback Resolution - rajtask1

### docs/proofs

- [docs/proofs/DETERMINISM_PROOF.md](../docs/proofs/DETERMINISM_PROOF.md) — Determinism Proof — Multi-Signal Aggregator
- [docs/proofs/ENFORCEMENT_READINESS_PROOF.md](../docs/proofs/ENFORCEMENT_READINESS_PROOF.md) — Enforcement-Readiness Proof
- [docs/proofs/EXHAUSTIVE_FAILURE_TAXONOMY.md](../docs/proofs/EXHAUSTIVE_FAILURE_TAXONOMY.md) — Exhaustive Failure Taxonomy
- [docs/proofs/FAILURE_EXHAUSTION_SUMMARY.md](../docs/proofs/FAILURE_EXHAUSTION_SUMMARY.md) — Failure Exhaustion + Determinism Proof - Deliverables Summary
- [docs/proofs/FINAL_AUDIT_REPORT.md](../docs/proofs/FINAL_AUDIT_REPORT.md) — FINAL AUDIT REPORT
- [docs/proofs/FORMAL_GUARANTEES.md](../docs/proofs/FORMAL_GUARANTEES.md) — Formal System Guarantees
- [docs/proofs/aggregation_replay_proof.md](../docs/proofs/aggregation_replay_proof.md) — Aggregation Replay Proof
- [docs/proofs/chaos_concurrency_report.md](../docs/proofs/chaos_concurrency_report.md) — Chaos Concurrency Report
- [docs/proofs/clean_clone_validation.md](../docs/proofs/clean_clone_validation.md) — Clean Clone Validation
- [docs/proofs/collapse_block_proof.md](../docs/proofs/collapse_block_proof.md) — Epistemic Collapse Block Proof
- [docs/proofs/confidence_scaling_proof.md](../docs/proofs/confidence_scaling_proof.md) — Confidence Scaling Proof — Multi-Signal Weighted Confidence
- [docs/proofs/contamination_audit.md](../docs/proofs/contamination_audit.md) — Epistemic Contamination Audit
- [docs/proofs/determinism-detection-demo.md](../docs/proofs/determinism-detection-demo.md) — Determinism Failure Detection Demo
- [docs/proofs/determinism-proof-v2.md](../docs/proofs/determinism-proof-v2.md) — Determinism proof v2
- [docs/proofs/determinism-proof.md](../docs/proofs/determinism-proof.md) — Formal Determinism Proof
- [docs/proofs/dgic_integration_proof.md](../docs/proofs/dgic_integration_proof.md) — Phase 2 Day 1 — DGIC Sealed Epistemic Envelope Integration Proof
- [docs/proofs/dgic_integration_replay_proof.md](../docs/proofs/dgic_integration_replay_proof.md) — DGIC Integration Replay Proof
- [docs/proofs/end_to_end_determinism_proof.md](../docs/proofs/end_to_end_determinism_proof.md) — End-to-End Determinism Proof
- [docs/proofs/entropy_corruption_report.md](../docs/proofs/entropy_corruption_report.md) — Entropy Corruption Report
- [docs/proofs/error-propagation-proof.md](../docs/proofs/error-propagation-proof.md) — Error Propagation Proof
- [docs/proofs/final-audit-report.md](../docs/proofs/final-audit-report.md) — Final Audit Report
- [docs/proofs/float_stability_report.md](../docs/proofs/float_stability_report.md) — Float Stability Report
- [docs/proofs/ledger_tamper_proof.md](../docs/proofs/ledger_tamper_proof.md) — Ledger Tamper Detection Proof
- [docs/proofs/malformed_signal_proof.md](../docs/proofs/malformed_signal_proof.md) — Malformed Signal Survival Proof
- [docs/proofs/nondeterminism-report.md](../docs/proofs/nondeterminism-report.md) — Nondeterminism Analysis Report
- [docs/proofs/replay_proof_report.md](../docs/proofs/replay_proof_report.md) — Replay Proof Report
- [docs/proofs/thread_safety_proof.md](../docs/proofs/thread_safety_proof.md) — Thread Safety Proof
- [docs/proofs/true_cross_process_proof.md](../docs/proofs/true_cross_process_proof.md) — True Cross-Process Replay Proof

### review_packets

- [review_packets/2026-04-11_rajya_integration.md](../review_packets/2026-04-11_rajya_integration.md) — Task Review — RAJYA Validation Engine Integration
- [review_packets/2026-04-28_sarathi_enforcement.md](../review_packets/2026-04-28_sarathi_enforcement.md) — Review Packet — Sarathi Pure Enforcement Token + Gate Layer
- [review_packets/FAILURE_EVIDENCE.md](../review_packets/FAILURE_EVIDENCE.md) — Phase 5 — Hardening - Failure Evidence & Validation
- [review_packets/PHASE2_RUNTIME_INTEGRATION_PROOF.md](../review_packets/PHASE2_RUNTIME_INTEGRATION_PROOF.md) — Phase 2 — Runtime Integration Proof
- [review_packets/PHASE3_PRODUCTION_VALIDATION_PROOF.md](../review_packets/PHASE3_PRODUCTION_VALIDATION_PROOF.md) — Phase 3 — Production Validation Proof
- [review_packets/PHASE4_CANONICAL_REGISTRATION.md](../review_packets/PHASE4_CANONICAL_REGISTRATION.md) — Phase 4 — BCAB / BCAES Canonical Registration
- [review_packets/PHASE5_CONSTITUTIONAL_VALIDATION_REPORT.md](../review_packets/PHASE5_CONSTITUTIONAL_VALIDATION_REPORT.md) — Phase 5 — Constitutional Validation Report
- [review_packets/REVIEW_PACKET.md](../review_packets/REVIEW_PACKET.md) — Sovereign Core — Phase 6 REVIEW_PACKET
- [review_packets/SOVEREIGN_CORE_CONVERGENCE_PROOF.md](../review_packets/SOVEREIGN_CORE_CONVERGENCE_PROOF.md) — FULL SOVEREIGN CORE CONVERGENCE PROOF

## Generated files

These 18 tracked CPython 3.13 cache files include names from older code layouts. Use current source for analysis.

- [app/__pycache__/__init__.cpython-313.pyc](../app/__pycache__/__init__.cpython-313.pyc)
- [app/__pycache__/contract_enforcement.cpython-313.pyc](../app/__pycache__/contract_enforcement.cpython-313.pyc)
- [app/__pycache__/dgic_adapter.cpython-313.pyc](../app/__pycache__/dgic_adapter.cpython-313.pyc)
- [app/__pycache__/enforcement_aggregator.cpython-313.pyc](../app/__pycache__/enforcement_aggregator.cpython-313.pyc)
- [app/__pycache__/engine.cpython-313.pyc](../app/__pycache__/engine.cpython-313.pyc)
- [app/__pycache__/insightbridge_adapter.cpython-313.pyc](../app/__pycache__/insightbridge_adapter.cpython-313.pyc)
- [app/__pycache__/main.cpython-313.pyc](../app/__pycache__/main.cpython-313.pyc)
- [app/__pycache__/observability.cpython-313.pyc](../app/__pycache__/observability.cpython-313.pyc)
- [app/__pycache__/schemas.cpython-313.pyc](../app/__pycache__/schemas.cpython-313.pyc)
- [feedback/__pycache__/feedback_event.cpython-313.pyc](../feedback/__pycache__/feedback_event.cpython-313.pyc)
- [feedback/__pycache__/learning_history.cpython-313.pyc](../feedback/__pycache__/learning_history.cpython-313.pyc)
- [policy_engine/__pycache__/learning_loop.cpython-313.pyc](../policy_engine/__pycache__/learning_loop.cpython-313.pyc)
- [policy_engine/__pycache__/policy_state.cpython-313.pyc](../policy_engine/__pycache__/policy_state.cpython-313.pyc)
- [policy_engine/__pycache__/policy_update.cpython-313.pyc](../policy_engine/__pycache__/policy_update.cpython-313.pyc)
- [policy_engine/__pycache__/reward_model.cpython-313.pyc](../policy_engine/__pycache__/reward_model.cpython-313.pyc)
- [tests/__pycache__/__init__.cpython-313.pyc](../tests/__pycache__/__init__.cpython-313.pyc)
- [tests/enforcement_abuse_tests/__pycache__/__init__.cpython-313.pyc](../tests/enforcement_abuse_tests/__pycache__/__init__.cpython-313.pyc)
- [tests/forbidden_usage_tests/__pycache__/__init__.cpython-313.pyc](../tests/forbidden_usage_tests/__pycache__/__init__.cpython-313.pyc)

### Empty package markers

- [api/__init__.py](../api/__init__.py)
- [app/__init__.py](../app/__init__.py)
- [evaluation_engine/__init__.py](../evaluation_engine/__init__.py)
- [integrations/__init__.py](../integrations/__init__.py)
- [security/__init__.py](../security/__init__.py)
- [task_selector/__init__.py](../task_selector/__init__.py)
- [tests/__init__.py](../tests/__init__.py)
- [tests/enforcement_abuse_tests/__init__.py](../tests/enforcement_abuse_tests/__init__.py)
- [tests/forbidden_usage_tests/__init__.py](../tests/forbidden_usage_tests/__init__.py)
- [tests/integration/__init__.py](../tests/integration/__init__.py)
- [tests/simulation/__init__.py](../tests/simulation/__init__.py)
- [tests/unit/__init__.py](../tests/unit/__init__.py)
