# PlayWM on Grid9: per-level choice of training length and planner setting, on dev tasks

Written and committed before the evaluations it calls for.

For each level there are two trained models: A (world model 5k steps, critic 15k) and B (the same models trained on
to world model 15k, critic 30k). The planner has two settings, "final" and "min" (sigma 0.5). Each level takes the one
of the four combinations with the most successes over dev task seeds 1038 and 1039 (100 tasks). Ties go in the order
A-final, A-min, B-final, B-min. No test-seed result (seeds 0 to 4) is used for the choice.

Missing dev results to run first: model A with both settings on dev seed 1039 (seed 1038 was run for both). Then the
chosen combination of every level is evaluated on task seeds 0 to 4 (results already computed for a combination are
reused, since the evaluation is the same computation). The reported result is that combination per level, seed 0 as
the headline and seeds 1 to 4 beside it, with the selection rule stated.
