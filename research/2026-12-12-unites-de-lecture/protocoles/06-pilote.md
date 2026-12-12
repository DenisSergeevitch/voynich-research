# Pilot lock, 12 December 2026

We have seen the pilot inventory and counts for each artificial key. The five main cases per passage are paired renderings. The three-letter unit `ntu` occurs only three times in the Latin short fitting document. This makes it possible to fail an important role while seemingly recovering almost every symbol. No pilot optimization has been run yet. [Generator](../src/controls.py) fixes tag-based SHA-256 seeds, value frequencies (one insert attempt with probability 0.105 per encoded element), secret codebook and the three negative treatments. A seeded one-cycle permutation of the IDs at alternate positions of every line is equivalent to the second key of the alternation control. All generators use pseudorandom sampling. The optional length changes are independently assigned inside each control message.

## First attempt

Estimate a starting homophonic single-letter key by the previously frozen code in the initials study, using its three starts (every start retained). Then optimize a variable key on the same fitting lines only. Allow an empty assignment, a single letter or one of 36 fixed two- and three-letter values. The language cost uses the conditional probabilities of emitted letters with line resets, backing off to shorter histories near the start of each line. Let F be the sum of negative log probabilities, N the number of input units, M the total output length, Z the total deletions, E the extra output letters relative to one per retained symbol. A proposed fitting cost in bits is

```text
F + 2 M KL2(observed letter proportions || model)
  + 4.15 Z - 1.75 E + 7 (number of non-singleton assignments)
```

The per-unit adjustments compensate for differing output lengths. These are penalties chosen for optimization. They do not represent a probability model of historically observed choices. Restrict Z to at most 20% and E to at most 22% of N, at most three empty and six expanded entries. These caps include the optional mixture and also protect against trivial reductions. The program will select its single best training solution among restarts. Smaller model families are nested. It will preserve all diagnostic alternatives for analysis. It does not select a key by testing it against the plaintext target.

A preliminary reading gate retains the previous maximum 3.50 bits per predicted fifth letter, minimum 4.00 bit advantage over five fixed within-line permutations of output letters, at most 1% unknown input signs and a check against a collapse of the letter distribution. We will compare an additional input-side order control that shuffles whole codes, preserving within-code output order. Performance on the pilot will determine the final gates before final controls are generated. Gains alone do not demonstrate word recovery. Count edit distance within lines, emitted strings per input symbol, exact lines, correct words at their exact locations, and confusion between unit roles. Mark identifiability issues separately for any two keys producing the same normalized string.
