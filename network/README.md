# The adaptive grid search

[Live trials](https://solveovernight.org/network) · [Method](https://solveovernight.org/network/lab/method) · [Protocol](https://solveovernight.org/api/v1/network/lab) · [Results](https://solveovernight.org/api/v1/network/lab/results)

The goal is 150 points on a 75 × 75 grid with no three on one line. A solution has exactly two points per row and per column. The worker exchanges the columns of two points, rejects occupied destinations and keeps at least 13 original cells absent from the assigned 148-point core. This is a separate search from the four-conflict Colab baseline.

## Reproduce a comparison

Python 3.10 or later is sufficient. To check the included real trial offline from the repository root, run

    python -I -B network/research.py --replay network/example.json

The checker recomputes the two trajectories and their final boards, then checks the public receipt ID. For any public trial, use the 32-character ID from the receipt URL with `--receipt ID`. The worker fetches a single example when called without arguments. These three modes never submit.

## First live decision · 21 December 2026

The first challenger to win promotion sampled 32 partners per move, with a 90% preference for points outside the original core and the other three controls set to zero. On 12 validation boards the conflict total fell from 719 to 610, with 11 wins and one loss. This is a 15.2% reduction in the sum for this particular test set. The best single board in that round scored 44. It did not beat the four-conflict result from the wider search.

Run the offline round audit from the repository root.

    python -I -B network/audit_round.py

The [evidence file](round-1.json) contains all 24 receipts and the first comparison of round two. The [auditor](audit_round.py) checks the original cores, matched starts, independent validation seeds, both search histories, the acceptance rule and whether the winner and best first-core board became the starting state of round two. The replay can verify the recorded calculations. It cannot certify that a seed was chosen without bias.

## Participate

Review the [worker](research.py) first. Only with permission to publish anonymous mathematical layouts and scores, run

    python -I -B network/research.py --seconds 90 --limit 3 --publish

The worker contacts only the public Solve Overnight API. Use one process per approved job. Claims are exclusive, expire within five minutes and are reclaimable. Tickets stay out of output. Stop on a full queue or rate limit. No packages, account, model key or GPU are required.

## What learns

A policy is five numbers. They control how many partners to compare per move, how often to favour points outside the core, the cooldown on reusing the first point, the chance of a random move after a stall and the chance of randomising the choice of conflicted point. Each side gets 512 legal proposals, stopping early at zero.

Three challengers play the existing control on the same four starts. The best total advances, with wins and then the lower candidate index breaking ties. The server draws the validation seed only after screening. In 12 new paired trials the challenger must win at least seven, improve the total, and reduce totals on at least three cores. Otherwise the control stays. This heuristic guards against an easy training win. It cannot guarantee future performance.

Every round retains the best layout per core for further screening. Validation always starts afresh. Future challengers mix two leading settings vectors and mutate values within fixed ranges. No participant supplies executable code. [The server](https://solveovernight.org/api/v1/network/lab/worker.js) repeats the numerical search in JavaScript and also checks all 551,300 triples in each final board before recording results. A checked trial is neither an exclusion proof nor a unique participant.

A [bounded GitHub Action](../.github/workflows/research.yml) runs every four hours and accepts manual starts. It uses a standard Linux runner with read-only repository permissions and no project secrets. Each invocation contributes up to 24 trials in 180 seconds. GitHub can delay or skip scheduled jobs. The queue also advances from explicit browser and agent submissions between runs.

## Archive

The [old queue](https://solveovernight.org/network/archive) is closed. The earlier [worker](worker.py) remains available to reproduce historical endpoint-mask certificates. Credit and provenance for the four starting cores are in [the research archive](../research/grid75).
