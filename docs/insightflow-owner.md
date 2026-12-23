# InsightFlow deployment checklist

Reviewed [RAJYA.md](https://github.com/BHIV-Engineering-Exchange/insight_flow-final/blob/c42ffc71119d1c07bbdaf74d4d6c70b15e61ded1/RAJYA.md) and the [ingestion handler](https://github.com/BHIV-Engineering-Exchange/insight_flow-final/blob/c42ffc71119d1c07bbdaf74d4d6c70b15e61ded1/app/api/telemetry.py) on `main`.

## Hold live testing

The owner reports production deployment and token provisioning. Compose publishes VM port 8122 to container port 8000. The approved public HTTPS route and secure token handoff remain pending. Keep the private audit Bucket internal. Port 8012 serves RAJYA artifacts separately. Do not use port 8031.

1. Ask infrastructure to confirm the HTTPS base URL, proxy routing to port 8122, and forwarding of `X-Insight-Token` on the telemetry routes.
2. Transfer the newly provisioned token using the approved secret manager. Set RAJYA's runtime `INSIGHTFLOW_TOKEN` and `INSIGHT_CLIENT_ID=text_risk_scoring_service`. Do not reuse previously shared values.
3. Set `INSIGHTFLOW_URL` to the HTTPS base without the ingestion path. Keep `INSIGHTFLOW_ENABLED=false` until the owner confirms both prerequisites and clears testing. Recreate containers after changing injected settings.

## After clearance

Enable delivery on the intended process and run `python demo_pipeline.py --check-insightflow` once. The command checks `GET /ready`, sends a synthetic event and verifies its audit ID and event contents using authenticated `GET /telemetry`. It creates a real private audit record. No Core task or RAJYA Bucket append occurs. Keep the token on the server. Check the Niyantran inspector during the subsequent end-to-end run.

The client retries timeouts and HTTP 503 at most twice with exponential backoff and jitter. It reuses every event field including the timestamp. An identical replay returns the original audit ID. A different payload with the same client and decision ID produces HTTP 409 (`CONFLICT`). HTTP 403 requires a credential or client correction and 422 requires a payload correction. Never regenerate an event with the same IDs to retry manually. If verification fails after acknowledgement, preserve the returned audit ID and investigate via authenticated lookup.

## Production handoff

The [Nginx example](../deploy/insightflow.nginx.conf.example) assumes a reverse proxy on the InsightFlow VM. It uses a reserved hostname and placeholder certificate paths. Infrastructure must supply DNS and certificates, restrict direct access to 8122, review proxy logging and validate with `nginx -t` before reloading. The sample excludes headers and query strings from its access log. Keep the private audit Bucket off the public network.

The RAJYA workflow consumes the existing `RAJYA_ENV_FILE` Actions secret. An authorized maintainer can provision runtime settings there if approved by the organization. Keep the token out of tickets, commits, CI output and chats.

### Production SSH setup

Existing deployments can use the original VM secrets. With neither host key setting configured, the first SSH connection on a cache miss trusts the presented key automatically. The workflow saves the hashed host entry and public key in the `rajya-production-ssh-v1` Actions cache. Subsequent transfers and cache hits require a matching key. Cache eviction or unavailability repeats first-use trust, which exposes the SSH password to possible server impersonation. Set a verified key below to avoid this risk and bypass the cache.

From a trusted VM console, run `cat /etc/ssh/ssh_host_ed25519_key.pub`. Copy only the public line beginning with `ssh-ed25519`. Never copy the private file without the `.pub` extension.

In GitHub, open **Settings → Secrets and variables → Actions → Variables → New repository variable**. Set `VM_HOST_KEY` to the public line. The workflow uses `VM_IP` and `VM_PORT` to construct the host entry. Use the SSH port, not the RAJYA HTTP port.

Alternatively, supply `VM_KNOWN_HOSTS` as an Actions secret or variable containing a verified OpenSSH entry. Use `host ssh-ed25519 PUBLIC_KEY` for port 22 or `[host]:port ssh-ed25519 PUBLIC_KEY` for a custom port. This setting takes precedence over `VM_HOST_KEY`. The original workflow at commit `2d74b6c` accepts only the `VM_KNOWN_HOSTS` secret.

After adding the setting, run the updated workflow on main. Validation checks the configured key before building. SSH verifies the actual server key during deployment. If the VM key changes, confirm the replacement through the trusted console before updating GitHub.

Production Compose mounts `rajya_state` at `/srv/enforcement-gateway/.rajya-data`. Before replacing a previous container, back up its SQLite state and migrate it into the named volume with ownership for UID 1000. Keep the old container data until the migrated history is verified. Protect backups as sensitive data. Restrict access to the RAJYA panel and trace API at the gateway.

## Delivery and recovery

The gateway persists enabled events in SQLite before delivery. A separate worker sends them, then reads back the matching audit using the server credential. The event and destination remain fixed. The database does not store the ingestion token. A delivery round includes up to three POST attempts for timeouts or 503. Unconfirmed deliveries use exponential delays with jitter for up to eight rounds including the initial submission. The standalone check uses only the immediate attempts. Acknowledged events only receive lookup retries. An interrupted claim expires after two minutes.

The panel matches execution, decision, trace, audit and artifact IDs across the latest 200 runs. `SENT` means a matching receipt arrived. `VERIFIED` means every submitted field matched the private audit record through InsightFlow. When retries are exhausted, reconcile the decision ID before taking further action. Permanent failures require correcting the credentials, payload or conflicting identifier. Terminal queue records older than 30 days are pruned after they leave panel history.
