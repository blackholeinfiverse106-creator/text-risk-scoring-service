# InsightFlow ingestion for RAJYA

Reviewed [InsightCore c0790d6](https://github.com/blackholeinfiverse74-svg/InsightCore/tree/c0790d6633284f2d1f4790116b23dd8e7a50ca79). The deployed revision and its active secrets are private to the operator.

## Resolve HTTP 403

The [handler](https://github.com/blackholeinfiverse74-svg/InsightCore/blob/c0790d6633284f2d1f4790116b23dd8e7a50ca79/insight-flow/main.py#L24-L57) checks a single raw token before persistence. There is no dataset ID field in this contract. The [deployment workflow](https://github.com/blackholeinfiverse74-svg/InsightCore/blob/c0790d6633284f2d1f4790116b23dd8e7a50ca79/.github/workflows/cicd.yml#L146-L168) creates `insight-flow/.env` from `INSIGHT_FLOW_ENV_FILE` when supplied. [Production Compose](https://github.com/blackholeinfiverse74-svg/InsightCore/blob/c0790d6633284f2d1f4790116b23dd8e7a50ca79/docker-compose.production.template.yml#L9-L20) injects this file into the service on port 8031.

**Existing shared-token deployment.** The owner can provision the same approved ingestion credential to the sender as `INSIGHTFLOW_TOKEN` and the receiver as `INGESTION_TOKEN`. Coordinate rotations with InsightBridge and other senders. Changing the server value alone interrupts those senders.

**Dedicated RAJYA credential.** To keep the Bridge token private, apply [the optional patch](insightflow-rajya.patch) from the InsightCore repository root. Copy the patch outside that repository first and substitute its path below.

```sh
git apply --check /path/to/insightflow-rajya.patch
git apply /path/to/insightflow-rajya.patch
```

1. Keep the existing Bridge credential explicitly configured as `INGESTION_TOKEN` on both Bridge and Flow. The patch does not accept a built-in fallback.
2. In the complete `INSIGHT_FLOW_ENV_FILE` deployment secret, retain existing settings and add `RAJYA_CLIENT_ID=text_risk_scoring_service` and a new, distinct `RAJYA_INGESTION_TOKEN`. Set RAJYA's `INSIGHT_CLIENT_ID` and `INSIGHTFLOW_TOKEN` to the corresponding values through the secret store. Rotate any credential previously shared in chat or transmitted over HTTP.
3. Rebuild and redeploy Flow through the owner's release process. Recreate the container after changing its environment. Provide a protected endpoint for the sender. Never commit secrets or print container environment values.
4. Verify both authorized clients, rejection of the dedicated token for another client, and rejection of missing or invalid tokens. Confirm the Flow bucket volume is writable.

## Verify the deployment

From the RAJYA project run `python demo_pipeline.py --check-insightflow` on the protected route. Match the printed decision ID with the Flow receipt and the operator's persisted decision file. The expected response is HTTP 200 with `{"status":"ingested","decision_id":"<same UUID>"}`. This check produces a synthetic event and does not invoke Core or append to the separate RAJYA Bucket on port 8012. Flow writes to its own mounted volume. A 500 persistence error needs a volume and permission check.
