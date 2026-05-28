# Simulation Section Sentence-Level Revision Log

This log follows the original experiment section order. Each item records the main sentence-level move rather than a word-by-word diff.

| Step | Original sentence / location | Revised move | Why changed |
|---|---|---|---|
| 1 | "The experiments are organized around one question..." | Replaced by a claim-led section opening about preserving deadline-constrained bit delivery. | Avoids a rhetorical question and states the evaluative purpose directly. |
| 2 | Same opening paragraph | Added three explicit evaluation claims: bit-level evidence, recovery-energy efficiency, and robustness. | Gives reviewers a map before the figures and tables. |
| 3 | "We consider a 50 m x 50 m..." | Recast as "We simulate..." with the same topology and entities. | Makes the protocol sound reproducible rather than descriptive. |
| 4 | "The blockers represent..." | Kept the blocker examples but shortened the list logic. | Preserves industrial realism without slowing the paragraph. |
| 5 | "A terminal--gateway link is blocked..." | Kept the geometric blockage rule and placed it after the topology. | Moves from scene to mechanism in a cleaner order. |
| 6 | "The experiments evaluate how generated bits move..." | Replaced with same-trace fairness statement. | The key review concern here is fair comparison, not only bit-flow description. |
| 7 | "The default parameters are summarized..." | Rewritten as a direct setup sentence tied to persistence-oriented evaluation. | Improves table entry and removes passive filler. |
| 8 | "The terminal, recovery-platform..." | Kept the height details but sharpened "located", "operates", and "fixed". | Clarifies the physical layer separation of terminals, platform, and gateways. |
| 9 | "Unless otherwise stated..." | Changed "multiple random seeds" to "five random seeds". | Uses the actual experimental protocol. |
| 10 | Table caption | Simplified to "Default simulation parameters..." | Cleaner and closer to journal table-caption style. |
| 11 | "Task arrivals follow..." | Split into two shorter sentences about non-uniform load and burst events. | Reduces sentence load and improves reproducibility. |
| 12 | "The same generated traffic model..." | Rewritten as "held fixed across baselines within each seed." | Makes the fairness condition explicit. |
| 13 | "The primary metrics are upgraded..." | Replaced by a reason: task counts can hide dropped data volume. | Adds motivation before definitions. |
| 14 | "Let Bgen be..." | Retained definitions with a clearer transition to bit fates. | Keeps notation stable while improving flow. |
| 15 | "Then..." before equation | Changed to "The successful bit volume is..." | Names the equation's role. |
| 16 | "We report..." | Changed to "The three primary metrics are..." | More decisive and less process-oriented. |
| 17 | "TBCR measures..." | Split into three metric definitions. | Each metric now has one job and one sentence. |
| 18 | "TCR, PTCR..." | Recast as diagnostic-only metrics. | Prevents readers from asking why these are not central. |
| 19 | "We compare eight recovery baselines." | Rewritten as baselines separating recovery, mobility, caching, and energy control. | Explains why these baselines are the right ablations. |
| 20 | Baseline descriptions | Kept all eight methods but shortened repeated clauses. | Reduces list fatigue while preserving experimental meaning. |
| 21 | "Table reports comprehensive..." | Replaced by the result claim: SWRS keeps recovered bit volume while reducing energy. | Turns the subsection from setup narration into Results writing. |
| 22 | Table discussion | Added exact TBCR comparisons: 74.0%, 29.3%, and 28.5%. | Grounds the main result in numbers. |
| 23 | Table discussion | Added RGB = 67.8% and EpB comparisons with greedy baselines. | Shows that completion is not achieved by wasteful recovery. |
| 24 | Table discussion | Added 26.7% and 32.1% recovery-energy reductions. | Gives the strongest quantitative support for the Lyapunov claim. |
| 25 | Fixed-platform result | Added an explicit caution about the compact topology. | Prevents overclaiming mobility when the fixed-platform row is similar. |
| 26 | Static relay result | Added contrast with static relay and no-recovery baselines. | Clarifies why a fixed blocked relay is not enough. |
| 27 | "Fig. decomposes..." | Replaced by a mechanism sentence explaining where the gain comes from. | Figures should support an argument, not merely exist. |
| 28 | Bit-flow paragraph | Added dropped-bit values for No Recovery, Direct Only, and SWRS. | Makes the bit-flow figure interpretable without visual inspection. |
| 29 | Bit-flow paragraph | Added recovered platform volume of 115.4 Gbit. | Quantifies the conversion from dropped bits to recovered bits. |
| 30 | Persistence opening | Replaced speed-based explanation with "SWRS remains stable..." | Starts the subsection with the result rather than the protocol. |
| 31 | Blocker-speed explanation | Kept the reason for fixed speed but moved it after the claim. | Avoids delaying the main observation. |
| 32 | Persistence paragraph | Added ABD range from 9.2 s to 28.9 s. | Defines the stress-test severity. |
| 33 | Persistence paragraph | Added No Recovery collapse from 56.5% to 7.2% TBCR. | Shows why persistence matters. |
| 34 | Persistence paragraph | Added SWRS stable near 74%, RGB rise, and EpB fall. | Turns the figure into a clear evidence ladder. |
| 35 | Service-window paragraph | Replaced general mechanism prose with direct-bit and relay-bit values. | Shows the actual traffic substitution mechanism. |
| 36 | Service-window paragraph | Added that cache is negligible in the default sweep. | Aligns the text with the plotted/source data and avoids unsupported cache claims. |
| 37 | Deadline paragraph | Rewritten around the hard-case question where ABD/D exceeds one. | Makes the experimental stress condition explicit. |
| 38 | Deadline paragraph | Added SWRS, greedy, and static-relay hard-case recovery ranges. | Gives the figure a clear comparative conclusion. |
| 39 | Lyapunov paragraph | Replaced "TBCR first improves..." with stable-plateau wording. | The original claim did not match the current CSV values. |
| 40 | Lyapunov paragraph | Added TBCR, delay, and EpB numeric ranges. | Grounds the control-parameter conclusion in data. |
| 41 | Prediction-window paragraph | Rewritten as a test of oracle-like cache forecasting. | Makes the purpose of the diagnostic clearer. |
| 42 | Prediction-window paragraph | Added SWRS stability and cache-only degradation numbers. | Shows why the comparison matters. |
| 43 | Prediction-window paragraph | Added the deadline-slack explanation for long look-ahead failure. | Explains the observed cache-only trend without overclaiming. |
| 44 | Limitations paragraph | Recast propagation modelling as a boundary of interpretation. | Separates scheduling conclusions from physical-channel realism. |
| 45 | Limitations paragraph | Kept calibration needs for chi, minimum rate, and blocker radius. | Preserves deployment relevance. |
| 46 | Multi-platform limitation | Rewritten to identify handover, collision avoidance, and localisation margins. | Makes future constraints more concrete. |
| 47 | Cache limitation | Added a scenario-dependent cache contribution paragraph. | Handles the default-zero cache result transparently. |

