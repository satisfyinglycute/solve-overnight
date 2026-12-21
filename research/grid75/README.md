# The four-conflict barrier

We asked whether 150 distinct cells of a 75 × 75 grid can have at most three collinear triples. The public [mission](https://solveovernight.org/mission) starts with four. Zero is the no-three-in-line target. The experiment below only excludes repairs in specific neighbourhoods. It gives no lower bound for arbitrary grids.

## Reproduce the finite search

From this directory, run Python 3.10+ with a C compiler available as cc. Set CC to a compiler path if needed.

    python replay.py
    python replay.py --through 10
    python replay.py --core 0 --through 11
    python replay.py --engine rings --through 8
    python check_eight.py

The first command checks all four cores and searches through six deletions. Greater depths can take minutes or hours. The text files give cells as x + 75y. Each has 148 different points and zero collinear triples. The records in runs.json are completed depths only. Node counts include repeated branches and may differ between compilers because tied pivots can be ordered differently. Both C programs share the same final test. The second drops the optimistic pruning step. The separate boundary argument in check_eight.py concerns zero conflicts only.

The first two inputs are the two configurations in [n74_rot4.few](https://wwwhomes.uni-bielefeld.de/achim/no3in/download/configurations/n74_rot4.few), shifted by (1,1). The others come from [n76_rot4.few](https://wwwhomes.uni-bielefeld.de/achim/no3in/download/configurations/n76_rot4.few), retaining coordinates 0 through 74 on both axes. We credit the original constructors, including Thomas Prellberg, and Achim Flammenkamp's archive. The MIT licence covers our software. The archived mathematical constructions retain their provenance.

## Why this search is exhaustive within each stated depth

For k omissions, exactly k + 2 new points must be inserted outside the original core. At most three can have any intact pair of old points collinear with them. Otherwise those pairs already give four different triples. Thus at least k − 1 insertions must be clean relative to the retained core.

1. For each possible insertion, list the old pairs it sees. These pairs are disjoint since the core has no triple. With r deletions left, more than r intact pairs makes that cell impossible as a clean choice.
2. Enumerate increasing choices of the required clean cells. Branch over both endpoints of each surviving pair. If a solution deletes both endpoints, it occurs in at least one branch. Fill spare deletions freely when the required count is met.
3. The faster program first pretends it can delete both endpoints of each blocker for the price of one. This can only increase the possible supply of later clean cells. A shortage even here safely prunes the branch.
4. For a complete deletion set, discard insertions seeing more than three surviving old pairs. Test the cheapest possible sum of those costs. If it fits, enumerate insertion subsets, adding all triples with earlier insertions exactly once by integer determinants. Any hit is recounted over all 551,300 triples.

The [network](https://solveovernight.org/network/method) uses an independent first-pivot test for exactly twelve deletions. Open masks still need deeper checking. Counts are neither distinct grids nor evidence of how many people participated.

## The first three live packets

Run **python followup.py** here to reproduce a second test using the first three public receipts. The Lab ran all three. The first pass ruled out 2,303 of 2,432 endpoint choices. Of the 129 survivors, 128 were in [packet 1](https://solveovernight.org/network/results/2d0fabe0db571a60e7694b0bad9195e6) and one was in [packet 3](https://solveovernight.org/network/results/f0defd1145d7be3bb89b7f13b921b641). [Packet 2](https://solveovernight.org/network/results/b8bf0f7437accc6a3ffac36289636c47) closed outright.

The follow-up reconstructs the blocking pairs by grouping directions about each candidate cell. It verifies all three digests, then tests whether ten later clean insertions can be made together with the same remaining deletions. It branches over every endpoint of the surviving pairs of each selected insertion and safely prunes shortages. No mask survived this stronger test. All three first-pivot families are excluded for exactly twelve omissions. The network receipts preserve the original first-pass counts.

This does not exclude the other 20,090 packet families or any grids outside the experiment.
