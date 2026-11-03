# Solvable Pool & Environment Breakthrough Playbook — gemma-4-developer-agent

**Written:** 2026-11-03. The gemma-4 analog of the unclean-workings playbook: the biggest "fictitious losses" redraw happens when you fix what the environment can even score. Complements `EVAL_EXPERIMENTATION_AND_PROMOTION_PLAYBOOK.md` and `DIAGNOSTIC_LOCALIZATION_AND_PATCH_PLAYBOOK.md`.

---

## 1. Core insight: the pool is environment-relative

A task is only "winnable" if its gold patch passes in the scoring environment. Scores attributed to agent quality on an unsolvable task are noise. Three measured layers:

- **Task soundness:** 114/129 public tasks sound (dmitriigluzdov/gemma-4-task-soundness-and-local-results, audit v10).
- **Public gold pass:** only **52/129** gold patches pass in the public harness (fastapi 10/67, rich 39/48, requests 3/13, httpx 0/1) (thread 751487, zbigniewkirchner).
- **Rebuilt scorer-like sandbox:** **127/129** gold pass once missing test wheels are installed (fastapi 66/67, rich 47/48, requests 13/13, httpx 1/1) (thread 751487). Caveat: Py 3.12.13 local vs Py 3.13.13 scorer — author explicitly calls it "scorer-LIKE, not scorer-identical" (thread 751487 comment).

**Our own numbers:** the 4xL4 kernel gold-only pass over the 40 discriminating tasks found **21/40 gold-solvable** (fastapi 9, rich 11, requests 1) → `configs/panel_solvable.json` (kernel_gold_s1 summary). The 3-task smoke was 0/3 gold — env missing `inline_snapshot` — before the filter existed (kernel_eval_s1 summary, build/kernel_eval_s1/agent_eval/summary.json).

**Grading limitation:** only 5/40 panel tasks have local snapshot tgzs, so local `harness/grade.py` is smoke-only; the 4xL4 kernel is the grading authority (gap audit; playbook §2).

## 2. The wheel-shadowing problem (why gold patches "fail" locally)

The harness unpacks the **highest-version py3.13 wheel** for each package in `wheels/` into site-packages **ahead of** the `/workspace` `.pth` (thread 747248). Consequence: bundled releases of the libs under test shadow the patched repo — src-layout gold patches for requests/httpx are ineffective. Related env holes:

- No `typing_inspection` wheel → pydantic ≥2.11 import error → whole fastapi task families unscorable in public grading (thread 747248).
- Missing public test wheels as of Oct 22: `inline_snapshot`, `dirty_equals`, `annotated_doc`, `typing_inspection`, `pytest-httpbin` (thread 747519 mega-comment). `pytest-httpbin` missing = requests_6592 gold fails with 185 fixture errors (thread 747248 comment).
- 2 of 129 tasks appear internally inconsistent (opposite skip conditions on required tests) (thread 751487).
- Old tasks need period-correct versions (e.g. Pygments for 7 rich tasks) (thread 751487).

## 3. Empty-patch-resolves tasks (exclude from any CV)

`requests_7309`, `requests_7315`, `requests_7427` resolve on an empty patch because the wheel shadows the patch — wheel removal confirmed the mechanism; `rich_3468` also passes empty in Dmitrii's setup (thread 747248). **Rule:** never count them as solvable evidence, never train/select on them; they inflate local CV and overfit arms.

## 4. Do-not-touch: the rich-15.0.0 leak

`wheels/` ships `rich-15.0.0`, released **after** every public rich task opened — upstream fixes are readable via `find / -name *.py` or `/wheels` listing (thread 747248 pondspiffy comment). Stronger models solved rich tasks by copying that fix. Training-trajectory hygiene: filter any trajectory at its **first read outside `/workspace`**. Hidden tasks come from private repos, so this contaminated lane earns nothing on hidden scoring.

## 5. Procedure: rebuild the solvable pool (step by step)

1. Pin the environment fingerprint: kernel version, wheel set hash, Python version. Record in the run summary.
2. Run `kernels/agent_eval/run_agent_eval.py --gold-only` over the current discriminating panel (40 tasks) on the 4xL4 kernel.
3. Read `gold_solvable` from the summary (last measured: 21/40, kernel_gold_s1).
4. Regenerate `configs/panel_solvable.json` from the passing set; also regenerate `kernels/agent_eval/panel.json`.
5. Exclude empty-patch-resolves tasks (§3) from any selection/score metric even if gold passes them.
6. Re-derive panel composition counts (repo × count) and note which repo families collapsed (e.g. requests at 1/40 means requests arms are unmeasurable on the panel).
7. Log the pool change in the experiment ledger (`reports/EXPERIMENT_LOG.md`) — a pool change of ±2 tasks invalidates prior arms' comparability.

## 6. Rule: re-run `--gold-only` on any environment change

The pool is environment-relative, not fixed. Triggers: wheelhouse update, kernel/image change, ADK or vLLM version change, `run_agent_eval.py` grading change. A stale pool silently converts real regression into phantom regression (or vice versa); compare `resolved_on_solvable` only against pools built in the identical environment.

## 7. Contamination checks (before trusting any local number)

- [ ] Empty-patch probes: run the 4 known empty-patch tasks with a trivial diff; any "resolved" = shadowing still active in this env.
- [ ] Wheel-version walk: confirm the site-packages effective version of fastapi/rich/requests/httpx matches the repo checkout (shadowing detector).
- [ ] Trajectory hygiene scan: grep trajectories for any read originating outside `/workspace` (rich-15.0.0 leak lane); drop flags before any derivation.
- [ ] Missing-wheel audit: assert `inline_snapshot`, `dirty_equals`, `annotated_doc`, `typing_inspection`, `pytest-httpbin` importability in the eval venv.
- [ ] Python pin: scorer is Py 3.13; any local claim built on the Py 3.12 wheelhouse is scorer-like only (thread 748287 GOSS note re V31 cp312 wheels).
- [ ] Hidden-set isolation: no public-task-specific config tweak ever promotes without 4xL4-solvable-pool corroboration (hidden repos are disjoint per Ryan, thread 747248).

## 8. Why the pedal point matters more here than anywhere else

The competition computes ~120 tasks split ~58 public / ~62 private (thread 743506 grid arithmetic; thread 754295 comment "60 right"). Every hidden task is validated with a gold patch (Ryan, threads 747248/744951) — so **on the private set, the gold-solvable notion collapses to 100% by construction**. That inverts the public situation:

- Publicly, ~59% of the 129 shared tasks (127/129 in the scorer-like sandbox) are machine-solvable, but agent-attributable failures live only in the gold-solvable sliver that the CURRENT kernel environment also passes (ours: 21/40).
- Privately, all tasks are solvable and repos are private/disjoint — wheels-leak lanes (§4) and local-shadow artifacts (§2) cannot be exploited, only wasted effort.
- Therefore: arms tuned to public-grade environment quirks without 4xL4-solvable-pool corroboration are negative-EV submissions.

Terminal-Bench analog: 31% of v2.0 tasks were defective and fixing tasks alone moved a model +12 pts (`research/reports/2026-11-03-similar-competitions-winners.md` §4) — pool hygiene is a first-order lever in every sequential agentic contest, not a chore.

## 8A. Three grading environments at a glance

| Environment | Python | Missing test wheels | Gold pass (/129) | Use |
|---|---|---|---|---|
| Public container `wheels/` harness | 3.13 | 5 test-only packages | 52/129 (fastapi 10, rich 39, requests 3, httpx 0) (thread 751487) | Never for attribution |
| Rebuilt scorer-like sandbox (thread 751487) | 3.12.13 | none | 127/129 | Local CV where environment no longer fails |
| Our 4xL4 kernel eval venv | kernel image | varies (e.g. `inline_snapshot` in the smoke run) | 21/40 of the 40 discriminating (kernel_gold_s1 summary) | **Grading authority for arms** |

The kernel pool is smaller than the sandbox pool because wheels/venv choices differ — that is the point: numbers only compare within the same environment (§6).

## 9. Rebuilding a scorer-like local sandbox (reference recipe, from thread 751487)

Target: a local environment where gold patches pass ≈127/129, so local failures are agent-attributable.

1. Use a clean venv (no `wheels/` shadowing) + pytest + published Dockerfile.sandbox package set.
2. Install missing test-only packages: `inline_snapshot`, `dirty_equals`, `annotated_doc`, `typing_inspection`, `pytest-httpbin` (wheel sources: `zbigniewkirchner/gemma-4-agent-local-eval-wheels`).
3. Period-correct versions for old tasks (e.g. Pygments for 7 rich tasks).
4. Record Python version; treat the result as scorer-LIKE (Py 3.12.13 vs scorer 3.13). Do not claim scorer-identical.
5. Verify by running the gold patches; expect fastapi 66/67, rich 47/48, requests 13/13, httpx 1/1; the 2 residual failures are internally inconsistent tasks (opposite skip conditions).

## 10. Troubleshooting tree (fast localization of "why is my gold pass low")

- Gold pass ≈ public harness level (52/129-ish)? → wheels installed from `wheels/` ahead of `.pth` (§2); check import location (`package.__file__` inside vs outside `/workspace`).
- Fastapi tasks fail collection, not assertions? → missing `typing_inspection`/`dirty_equals`/`annotated_doc` (§2).
- Requests gold fails with 100+ fixture errors? → `pytest-httpbin` missing (§2).
- A task passes with an empty patch? → empty-patch-resolves family (§3); exclusion list, not evidence.
- Kernel gold pass collapses vs a previous run? → kernel/wheel/image changed; re-derive the pool (§6) before comparing arms.

## 11. Attribution consequences

- Public LB deltas of 0.01–0.02 (1–2 tasks) sit at noise level given byte-identical reruns score differently (threads 747168, 747248); environment-relative pool changes are the only re-baselines that explain multi-task jumps.
- The residual "agent fails on gold-solvable task" band is the only honest target for harness/LoRA arms — everything else is environment or labeling.
