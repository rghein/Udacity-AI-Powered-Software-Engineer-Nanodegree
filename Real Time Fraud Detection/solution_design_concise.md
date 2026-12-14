# Real-Time Fraud Detection

## 1. Requirements and architecture

Replace batch processing with continuous ML scoring and analyst alerts. The system must capture replayable transactions, handle **1,000 transactions per second**, scale with demand, and expose operational health. Acceptance confirms durable capture; scoring follows asynchronously. Assume Azure and an existing Python-compatible model. Model training and payment blocking are outside the proposed scope.

| Service | Responsibility | Trigger / input | Output |
|---|---|---|---|
| Transaction intake | Validate and capture transactions. | Authenticated HTTP submission from bank systems. | TransactionAccepted; acknowledge only after durable publication. |
| Fraud analysis | Run the existing ML model. | TransactionAccepted. | TransactionScored, including score, model version, and alert decision. |
| Analyst alerts | Save qualifying alerts and serve analysts. | TransactionScored; dashboard requests. | Saved alerts, query responses, and live notifications. |

```mermaid
flowchart LR
    Bank[Bank systems] -->|HTTP submission| Intake[Transaction intake]
    Intake --> Accepted[(Accepted stream)]
    Accepted --> Scoring[Fraud analysis and ML model]
    Scoring --> Scored[(Scored stream)]
    Scored --> Alerts[Analyst alerts and API]
    Alerts --> DB[(Alert database)]
    UI[Analyst dashboard] -->|Queries| Alerts
    Alerts -->|Live updates| UI
    Accepted -->|Capture| Archive[(Compliance archive)]
    Scored -->|Capture| Archive
```

*Figure 1. Logical solution architecture.*

The fraud analysis service loads and runs the ML model directly. The analyst service supplies the frontend API. Durable streams decouple service availability, while compatible event contracts remain necessary. HTTP provides immediate submission acknowledgements and query responses; Server-Sent Events allow the server to send live updates to the browser.

<!-- page -->

## 2. Events and consumer coordination

| Event | When and why | Publisher → consumer | Payload summary |
|---|---|---|---|
| TransactionAccepted | A valid transaction is durably captured for scoring and replay. | Intake → fraud analysis | Transaction ID, timestamp, amount, currency, tokenized account reference, model inputs. |
| TransactionScored | Inference completes; retain every result and identify alert candidates. | Fraud analysis → analyst alerts | Source ID, score, classification, model/policy versions, threshold decision, dashboard summary. |

Both carry an event ID, schema version, processing-run ID, and trace context. Exclude raw payment credentials. The dashboard summary avoids a synchronous lookup to intake.

```mermaid
flowchart LR
    I[Intake publisher] -->|TransactionAccepted| P0
    I -->|TransactionAccepted| P1
    subgraph Accepted["Event Hubs: accepted stream"]
        P0[Partition 0]
        P1[Partition 1 and additional partitions]
    end
    subgraph Group["Consumer group: scoring-live"]
        W0[Scoring replica A]
        W1[Scoring replica B]
    end
    P0 -->|Assigned owner| W0
    P1 -->|Assigned owner| W1
    W0 -->|Durable result| Results[(Scored stream)]
    W1 -->|Durable result| Results
    W0 -.->|Persistent event failure| Q[(Accepted-event quarantine)]
    W1 -.->|Persistent event failure| Q
    Q -->|Investigate and authorize retry| Ops[Operations]
```

*Figure 2. TransactionAccepted: producer, partitioned stream, scoring consumer group, and quarantine. Each transaction is routed to one partition; ownership shown is illustrative.*

```mermaid
flowchart LR
    S[Scoring publisher] -->|TransactionScored| P0
    S -->|TransactionScored| P1
    subgraph Scored["Event Hubs: scored stream"]
        P0[Partition 0]
        P1[Partition 1 and additional partitions]
    end
    subgraph Group["Consumer group: alerts-live"]
        A0[Analyst replica A]
        A1[Analyst replica B]
    end
    P0 -->|Assigned owner| A0
    P1 -->|Assigned owner| A1
    A0 -->|Qualifying result| DB[(Alert database)]
    A1 -->|Qualifying result| DB
    A0 -.->|Persistent event failure| Q[(Scored-event quarantine)]
    A1 -.->|Persistent event failure| Q
    Q -->|Investigate and authorize retry| Ops[Operations]
```

*Figure 3. TransactionScored: producer, partitioned stream, analyst consumer group, and quarantine. Non-qualifying results require no alert; notify browsers after saving new alerts.*

Replicas of each consuming service share its named Kafka consumer group. **Each partition has one assigned consumer within that group at a time.** Membership changes trigger rebalancing; extra replicas beyond partition count do not add consumption parallelism. Independent reconciliation and replay readers use separate groups.

Consumer groups coordinate ownership, but crashes and rebalancing can still cause redelivery. Use at-least-once delivery with stable transaction/run-based IDs, unchanged retry content, and unique alert records. The first durable result is canonical. Commit offsets only after durable output or quarantine, without skipping unfinished events. This gives **effectively-once saved alerts**, not exactly-once model execution or browser notification delivery.

<!-- page -->

## 3. Transaction journey and analyst frontend

```mermaid
sequenceDiagram
    participant B as Bank
    participant I as Intake
    participant E as Event streams
    participant S as Scoring
    participant A as Analyst service
    participant U as Dashboard
    B->>I: Submit transaction
    I->>E: Publish TransactionAccepted
    E-->>I: Durable confirmation
    I-->>B: Accepted
    E->>S: Deliver accepted event
    S->>S: Run model
    S->>E: Publish TransactionScored durably
    E->>A: Deliver scoring result
    A->>A: Persist qualifying alert
    A-->>U: Notify after saving
    U->>A: Query saved alerts
    A-->>U: Alert data
```

*Figure 4. End-to-end transaction sequence.*

Use one dashboard with an alert list, time/score filters, and a detail panel. Fetch bounded pages of summaries using cursor pagination and load details only when selected. Backend filtering and indexed queries limit database work.

Server-Sent Events provide small update hints. Coalesce notifications to avoid excessive queries; refresh periodically and after reconnection to recover missed updates. Show connection status and last successful refresh. The saved alert is the source of truth, so a lost notification does not lose the finding. Proposed page sizes and refresh settings are in Appendix A.

Authorize every query and subscription through bank sign-in. Use HTTPS, mask account data, audit sensitive access, and exclude alert data from shared caches. Managed identities and Key Vault protect service access and secrets.

<!-- page -->

## 4. Technology choices and deployment

| Layer | Technology | Reason |
|---|---|---|
| Frontend | HTML/CSS/JavaScript on Blob Storage | Static assets; no frontend server needed. Alert data remains protected by the API. |
| Services | Python; FastAPI for HTTP APIs | One language, typed validation, existing model compatibility. |
| Hosting | Docker on Azure Container Apps | Independently deployed services and elastic replicas without managing Kubernetes. |
| Messaging / archive | Event Hubs Standard, Kafka-compatible endpoint; Capture to Blob Storage | Partitioned replayable streams and long-term archives without managing brokers. Quarantine uses separate event hubs. |
| Alert storage / analytics | Managed PostgreSQL primary, high-availability standby, and read replica when needed | Transactional writes and uniqueness on primary; historical read scaling on replica. A standby supports failover and is not the analytical read replica. |
| Live updates | Server-Sent Events; PostgreSQL LISTEN/NOTIFY | Database notifications fan out to serving instances. Save alert and notify in the same transaction. |
| Monitoring | OpenTelemetry; Azure Monitor, Application Insights, Log Analytics | Correlated application and infrastructure telemetry. |

**Trade-offs:** Events buffer outages but delay results; retries require deduplication. Managed services reduce administration but add provider dependence and baseline cost. Keeping the model and frontend API in existing services reduces deployments but couples their scaling. Read replicas isolate analytics but add cost and stale-read risk. Initially omit a separate backend dedicated to the frontend, a cache, and a service mesh; add them only for demonstrated needs.

<!-- page -->

### Technology deployment and telemetry

```mermaid
flowchart TB
    Bank[Bank systems] -->|HTTPS| Intake
    Static[Blob Storage: dashboard assets] --> Browser[Analyst browser]
    Browser -->|HTTPS queries and live updates| Alerts
    subgraph Apps["Azure Container Apps: service replicas"]
        Intake[Intake: Python and FastAPI]
        Scoring[Scoring: Python and ML model]
        Alerts[Analyst alerts: Python and FastAPI]
    end
    Intake --> Accepted[Event Hubs: accepted]
    Accepted -->|scoring-live group| Scoring
    Scoring --> Scored[Event Hubs: scored]
    Scored -->|alerts-live group| Alerts
    Alerts -->|Writes and recent-alert reads| Primary[(PostgreSQL primary)]
    Primary -->|High availability| Standby[(Failover standby)]
    Primary -->|Asynchronous replication| Replica[(Analytical read replica)]
    Alerts -->|Historical queries| Replica
    Accepted -->|Capture| Archive[(Blob Storage: compliance archive)]
    Scored -->|Capture| Archive
    Scoring -.->|Failed accepted events| Q[Event Hubs: quarantine]
    Alerts -.->|Failed scored events| Q
    Q -->|Capture| Archive
    Apps -.->|OpenTelemetry and logs| Monitor[Azure Monitor / Application Insights / Log Analytics]
    Accepted -.->|Broker health| Monitor
    Scored -.->|Broker health| Monitor
    Primary -.->|Database and replication health| Monitor
    Archive -.->|Archive health| Monitor
    Monitor -->|Operational incidents| Ops[Operations]
```

*Figure 5. Technology-level deployment and telemetry. Consumer-group labels connect workers to their streams. The analytical replica is added as read demand grows; optional infrastructure does not add a business microservice.*

<!-- page -->

## 5. Observability and measurable objectives

Measure **latency, throughput, and availability explicitly**. The objectives below are proposed engineering targets to validate with the bank, not legal requirements. Evaluate latency and availability over a rolling 30 days, including outages and maintenance; exclude marked replay from live pipeline measurements.

| Measure | Objective | Instrumentation and calculation |
|---|---|---|
| Scoring latency | At least 99% of accepted transactions scored within 2 seconds of durable acceptance. | Unique on-time durable results / unique accepted transactions whose deadlines passed. |
| Alert latency | At least 99% of qualifying results become queryable alerts within 1 second of durable result publication. | Unique on-time saved alerts / qualifying results whose deadlines passed. Measure on the primary. |
| Query latency and success | At least 99% of valid, authorized alert queries succeed within 500 ms at service ingress. | Successful on-time responses / eligible requests, including errors and timeouts. |
| **Intake throughput** | Sustain **1,000 unique transactions per second** at peak while meeting latency objectives and without a continuously growing scoring backlog. | Count unique durably accepted transaction IDs per measurement interval; also measure scoring completions and pending-event age. Capacity-test protocol: Appendix A. Low offered traffic is not a capacity failure. |
| **Intake availability** | At least **99.9%** of valid, authorized live submission attempts receive a durable-acceptance response within the intake response deadline. | Successful acceptance responses / eligible attempts over 30 days. Include server errors, overload rejection, dependency failures, and response timeouts; exclude invalid/unauthorized requests. Deadline: Appendix A. |

Missing processing outcomes count as failures. A scheduled task reconciles IDs across accepted/scored streams and alert storage, retaining checkpoints in PostgreSQL. Use consistent broker timestamps and synchronized clocks. Edge request logs and intake counters measure availability; external synthetic submissions detect reachability failures and inactivity in real traffic. A lost acceptance response counts as an availability failure even if the transaction was safely captured; retry with the same ID.

OpenTelemetry exports counters, duration histograms, and spans to Azure Monitor/Application Insights. Structured logs go to Log Analytics through one collection path. Platform diagnostics supply consumer lag, backlog age, throughput throttling, resource usage, database health, replica lag, and archive freshness. Figure 5 shows these collection paths.

Propagate trace context through event headers and instrument publication, consumption, inference, database writes, and HTTP queries. Correlate metrics to logs using service, environment, and time window, then follow trace/span IDs across services. Keep transaction/event IDs in logs, not metric labels. Sample routine traces, retain error logs, and keep objective measurements independent of sampling. Restrict telemetry access and exclude sensitive payloads.

A shared dashboard displays all five measures and dependency health. Alert operators on sustained objective failures, stalled consumers, unacceptable replica lag, interrupted archiving, or missing telemetry. Group repeated alerts and provide dashboard links and recovery guidance. Appendix A holds initial trigger settings. Analysts receive fraud findings; operations receives system incidents. Model accuracy requires separate evaluation against labeled outcomes.

<!-- page -->

## 6. Scaling and resilience

Use a zone-redundant Container Apps environment with warm replicas across zones where supported, plus PostgreSQL zone-redundant high availability. Scale down after peaks and cap replicas to protect downstream systems. Warm capacity costs money but reduces startup delay and single-instance exposure.

| Component | Scaling approach |
|---|---|
| Intake | Add stateless replicas with HTTP demand; apply backpressure if messaging stalls. |
| Fraud analysis / live analytics | Add consumers with backlog; consumer groups rebalance partition ownership. Partition count, inference time, and model memory bound useful parallelism. |
| Analyst alerts | Scale for scored-event backlog, queries, and Server-Sent Events connections; bound connection pools across replicas. |
| Messaging | Provision partitions and throughput headroom. Auto-inflate increases throughput capacity; reductions require a monitored procedure. Include both streams, quarantine, and replay in capacity planning. |
| PostgreSQL analytics | Add asynchronous **read replicas for historical dashboards and analytical queries**. Keep writes and newest-alert reads on primary to preserve timely visibility. Route read queries explicitly, monitor replication lag, and display data freshness. Replicas offload reads but do not increase primary write throughput. |
| Historical replay | Use temporary, rate-limited workers on separate streams and groups so historical work does not overwhelm live scoring. |

| Failure / shared dependency | Mitigation, possible loss, and recovery |
|---|---|
| Service crash or redelivery | Retry using stable IDs. Commit after durable output; database uniqueness prevents duplicate saved alerts. Notify only for a newly saved alert; periodic browser refresh recovers missed hints. |
| Persistent event-specific error | Durably quarantine the original event, source position, and reason before committing. Alert operations, correct the cause, and reprocess. This remains a pipeline objective failure. |
| Broker/database outage | Use managed redundancy, back off, and pause consumers rather than quarantining valid events. Intake returns retryable failures; the bank retains source records until acceptance. Accepted work is protected only within retention and storage durability limits. |
| Database loss or corruption | Restore backups and rebuild missing alerts from retained scoring results using original IDs and policy decisions. Suppress recovery notifications. Backups can omit recent writes; retained results fill the gap if available. |
| Archive or analytical-replica failure | Preserve stream data, recover Capture, and check archived partition ranges before expiry. Uncaptured records can be lost beyond retention. Rebuild a failed read replica from primary; historical queries may pause while current-alert operations continue. |
| Regional/identity failure | One region remains a shared failure domain. Add cross-region recovery if required; otherwise wait for recovery. Reuse the bank's resilient identity provider and fail closed for unauthorized access during identity failures. |

The event namespace, primary database, archive account, region, and identity service remain shared dependencies. Bank source records may recover lost inputs but not original decisions. Agree recovery-time and data-loss objectives with the bank. Figure 6 shows recovery; Appendix A lists retention settings.

<!-- page -->

## 7. Recovery and replay

```mermaid
flowchart LR
    Backup[(PostgreSQL backup)] -->|Restore| DB[(Recovered primary)]
    Live[(Retained scoring results)] --> Rebuild[Controlled alert rebuild]
    Archive[(Blob Storage archive)] -->|Historical scoring results| Rebuild
    Rebuild -->|Original IDs and policy decisions| DB
    Archive -->|Original transactions| Replay[Authorized replay job]
    Replay --> Input[Separate replay input stream]
    Input --> Worker[Rate-limited scoring worker]
    Model[Retained model and input features] --> Worker
    Worker --> Output[Separate replay results]
    Q[(Quarantined events)] -->|Correct cause and authorize| Replay
```

*Figure 6. Restoration, investigation, and replay. Rebuild and replay suppress live notifications. Replay results are excluded from live service-level objective measurements.*

Preserve model artifacts, feature inputs, scoring decisions, and policy versions for authorized historical investigation. Rebuild alerts from scoring results starting before the database restore point; overlap and unique IDs cover uncertain writes. Quarantine repair is an explicit operation, not ordinary retries.

Validate duplicate handling, rebalancing during replica failure, quarantine recovery, backup restoration, archive completeness, and replay isolation. Test peak traffic with a failed replica and an active replay job, verifying latency, availability, and backlog stability. Selecting managed services does not prove capacity or guarantee zero loss.

<!-- page -->

## Appendix A. Proposed values to validate

These are initial engineering settings, not additional business requirements. Confirm them through load/recovery tests and bank agreement before deployment. The required peak remains 1,000 transactions per second; the main observability table defines the service-level objectives.

| Area | Initial setting / validation |
|---|---|
| Throughput test | Offer sufficient valid, unique traffic to sustain at least 1,000 accepted transactions/second, averaged in each one-minute window of a 15-minute steady-load test after warm-up. Verify scoring keeps pace, backlog does not grow continuously, and latency targets hold. Repeat with one failed replica and capped replay. |
| Intake availability deadline | A successful response confirms durable capture within 1 second of the attempt reaching the public service boundary. Instrument edge outcomes and synthetic reachability separately so a service outage cannot disappear from monitoring. |
| Dashboard settings | 50 summaries/page; coalesce update-triggered refreshes to at most one/second; reconcile every 30 seconds and after reconnection. |
| Warm capacity / retry | At least two warm replicas per service in a zone-redundant environment. Quarantine event-specific failures after five attempts; retry dependency outages with capped exponential backoff and jitter. |
| Operational alerts | Notify/page for deadline failures above 1% over 5 minutes with at least 100 eligible inputs; page for pending-event age above 10 seconds for 2 minutes or no scoring progress for 1 minute with work pending. |
| Availability / telemetry alerts | Page for intake failures above 0.1% over 5 minutes with at least 1,000 eligible attempts, or two consecutive failed one-minute synthetic acceptance probes. Flag two missed reconciliation runs or 5 minutes without expected telemetry. |
| Archive / replica health | Page on Capture failure or archive delay above twice its configured capture interval while events flow. Start with a historical-query freshness warning when replica lag exceeds 30 seconds; tune to reporting needs. |
| Retention / backups | Seven days of Event Hubs retention; initial 14-day PostgreSQL restore window. The bank defines legal archive retention, immutability, holds, permitted locations, and access. Verify archive completeness before events expire and test restores; backups are not assumed lossless. |
