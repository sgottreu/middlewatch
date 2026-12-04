# Script First: A Field Guide to Python and AI for Ops Engineers

Exported 4 Dec 2026 from the Claude Doc of the same name (the doc stays the working copy).

Working outline for a self-published technical ebook. Status: early idea, chapter list only.

## The hook

Most AI-for-ops content assumes the AI is the answer. This book takes the opposite stance: write the script first, and bring in a model only for the narrow, fuzzy parts where a script can't cope. Each chapter takes one real ops chore, shows the plain Python version, then shows where (and whether) an AI step earns its place, and how to add it safely.

## Part 1: The ground rules

1. **Script or agent?** A simple test: predictable input gets a script; messy text, judgement calls or summaries get AI, and only for that narrow part.
2. **Your ops toolkit in Python.** Subprocess, requests, logging, config, and making scripts safe to run twice.

## Part 2: Chores where a script wins

3. **Health checks and probes.** Endpoints, certs, disk, and alerting only when it matters.
4. **Config drift.** Comparing what's running against what's in git, and comparing namespaces or environments against each other (dev against prod) for ConfigMaps, Secrets, deployments and cron jobs. A script does the diffing; AI sorts the expected differences from the suspicious ones.
5. **Safe deploys.** Pre-checks, snapshots, rollback and dry runs.

## Part 3: Where AI actually earns its keep

6. **Making sense of messy logs.** The script filters and groups; the model explains only the odd clusters.
7. **Ticket triage.** Sorting free-text tickets into queues, with a confidence cutoff that falls back to a human.
8. **Incident summaries.** Turning a chat thread and timeline into a draft postmortem.
9. **Picking the right runbook.** Retrieval over your docs, so the model suggests and a person runs.

## Part 4: Doing it safely

10. **Guardrails.** Read-only by default, approval gates, structured output and validating it.
11. **Cost and failure.** Logging spend per run, timeouts and retries, and what happens when the model is wrong.
12. **When to rip the AI back out.** Measuring whether it's actually helping.

## More chores to slot in (cut any that don't fit)

13. **Certificate and secret expiry.** Pure script territory; no AI needed. A good "you don't need a model for this" chapter.
14. **Capacity and cost reports.** A script pulls the numbers; AI writes the plain-English "what changed this week" summary.
15. **Alert noise.** A script groups duplicate alerts; AI spots which clusters are really one incident. A classic pain point.
16. **On-call handoffs.** AI drafts a shift summary from the alerts and chat.
17. **Change review.** AI flags risky bits in a config diff or pull request before a person approves it.
18. **Stale resources.** A script finds orphaned volumes, old images and unused namespaces.
19. **PVCs running out of space.** Pure script: check usage, track the trend, and predict when each volume fills so you act before it does.
20. **Pre-deploy manifest checks in CI/CD.** A script walks every ConfigMap, Secret, PVC and image a deployment refers to and fails the pipeline if anything is missing, heading off CreateContainerConfigError at 2 a.m. Optional AI step: explain in plain English why a manifest failed.
21. **Root-cause analysis from logs and code.** A script pulls the error and stack trace; an agent follows it into the codebase, reads the function involved and recent commits, and suggests a likely cause and fix. Read-only, with a person deciding what to do. Candidate showcase chapter.
22. **Database migration checks.** A script checks each migration has a rollback, runs in order, and won't lock big tables; AI reviews the SQL diff and flags risky bits, like dropping a column the code still reads. Pairs with chore 17 (change review).
23. **Deployment-to-repo annotations.** Annotate each deployment with its code repo, commit and owner so an agent can go from a failing pod straight to the right code. A script checks every deployment carries them and fails CI if one doesn't. Groundwork for chore 21 (root-cause analysis); place it just before that chapter.
24. **Monitoring Kafka.** A script watches consumer lag, under-replicated partitions and broker health, and alerts only when lag keeps growing rather than on brief spikes. Optional AI step: link a lag spike to a recent deploy or a slow consumer and explain it in plain English.
    *Kafka notes:* lag is visible on demand via the consumer-groups CLI and the client `records-lag-max` metric over JMX (Java Management Extensions, the JVM's way of exposing internal stats). Brokers expose live rates (messages in per second, bytes in/out) but keep no history and have no built-in alerting, so people add Burrow, kminion or a Prometheus JMX exporter plus Grafana. That gap is where the script fits.
25. **Testing your ops code.** Tests for the things you own on the platform: your automation scripts themselves, policy checks on manifests, and post-deploy smoke tests that confirm an app actually came up healthy. AI can help draft the tests; a person reviews them.

## Ground rules for the examples

- Every example uses made-up services, hosts and logs. Nothing from Verizon's systems, code or data.
- Run the idea past Verizon Ethics before publishing.

## Open questions

- Audience: working ops/SRE engineers, or people moving into ops?
- Length: a short field guide (60 to 100 pages) or a fuller book?
- Which AI provider(s) the examples use, or keep them provider-neutral?
- Companion code repo: free, or part of a paid bundle?

## Related ideas: courses and YouTube

- Niche options weighed: agentic AI for people running production infrastructure (the judgement part: what's safe to hand an agent, approval gates, spotting failure), or a beginner DevOps path (Linux → Git → Docker → Kubernetes → CI/CD → AWS → end-to-end capstone).
- Concern: both topic areas are crowded; standing out comes from who teaches and how.
- YouTube works best as a shop window for a course, book or mentoring; ads need 1,000 subscribers and 4,000 watch hours first.
- Low-risk way to find the niche: film what's already being built and see what people respond to.
- Udemy is free to publish but takes a large cut of marketplace sales.
- This book could anchor a course or video series later.
