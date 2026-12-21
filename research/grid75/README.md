# The four-conflict barrier

We asked whether 150 distinct cells of a 75 × 75 grid can have at most three collinear triples. The public [mission](https://solveovernight.org/mission) starts with four. Zero is the no-three-in-line target. The experiment below only excludes repairs in specific neighbourhoods. It gives no lower bound for arbitrary grids.

## A local exclusion through eleven omissions

The exhaustive solver reported no layout with three or fewer conflicts that keeps at least 137 points from any of these four cores. The same holds after rotations and reflections. The 32 resulting cores have at most 16 points in common pairwise. A 150-point set keeping at least 137 from two would need at least 124 common points by inclusion and exclusion. Thus these neighbourhoods are disjoint.

At exactly k omissions there are C(148,k) choices for the old cells removed and C(5477,k+2) choices of new cells. Multiply the sum over k = 0 through 11 by 32. This gives **258339066279688147868444431684112024440501254812564124032 distinct 150-cell sets** covered by the exclusion. This is the size of the mathematical neighbourhoods. The program pruned whole branches and visited 179,866,625 search nodes, with repeats. Run **python volume.py** to check the count and the intersections. It assumes the logged exclusions and does not itself verify the search.

This computer-assisted result awaits independent review. The entire space has about 7.78 × 10²⁹⁸ possible sets. Many are easy to reject. The useful constraint is the minimum of twelve omissions needed to beat four around these particular cores.

## A tight result for the actual starting layout

Add cells 34 and 3075 to core0. **python check_start.py** reconstructs this 150-point witness and checks all 551,300 triples with integer arithmetic. Exactly four are collinear. The witness retains the entire first core. Replacing at most eleven of its 150 points leaves at least 137 of that core, so the eleven-omission exclusion makes four the exact minimum throughout that neighbourhood.

There is a useful constraint on a possible twelve-move improvement. It must keep both 34 and 3075, since changing either would allow at most eleven core omissions. In particular, any zero-conflict layout exactly twelve moves away must break all four pairs (1078, 3688), (5059, 5434), (3142, 3147) and (3539, 4699). The pairs are disjoint. Even a three-conflict improvement has to break at least one. These conditions do not imply that such an improvement exists.

## Reproduce the finite search

From this directory, run Python 3.10+ with a C compiler available as cc. Set CC to a compiler path if needed.

    python replay.py
    python replay.py --through 10
    python replay.py --through 11
    python volume.py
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
