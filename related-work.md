# Related work, and what is new here

The study itself is described on the [overview page](README.md).

- **Going along with the user.** Models that echo the user are studied as sycophancy
  ([Sharma et al., ICLR 2024](https://arxiv.org/abs/2310.13548)), also for medical misinformation ([Chen et al., npj Digit. Med. 2025](https://doi.org/10.1038/s41746-025-02008-z)), and questions built on a false premise
  are a known failure of QA systems and LLMs ([Kim et al., ACL 2021](https://arxiv.org/abs/2101.00391); [Hu et al., ACL 2023](https://arxiv.org/abs/2307.02394)). The closest precedent is
  [Kaur et al., Findings of ACL 2024](https://arxiv.org/abs/2312.08800): health claims posed with increasing presupposition are agreed with more often; a retrieval-backed
  system agrees less often, but still does. In clinical vignettes, models elaborate on a fabricated
  detail in 50–82% of outputs ([Omar et al., Commun. Med. 2025](https://doi.org/10.1038/s43856-025-01021-3)). In that work the model has no authoritative record to
  check, or the retrieved page supports the claim. Work on knowledge conflicts sets context against
  the model's memory ([Xie et al., ICLR 2024](https://arxiv.org/abs/2305.13300)).
- **Agents and the user's claim.** Closer to this study, tool-calling agents act on a user's claim
  that a tool result contradicts, such as that only one record matches when the lookup counts two; a
  prompt instruction reduces this, but for most agents it also suppresses the action when the user is right
  ([Zhao Y. et al., 2026, preprint](https://arxiv.org/abs/2611.17639)). Financial agents lose little accuracy under user rebuttals but much
  more when a user preference that contradicts the answer is placed in the prompt or returned by a
  memory tool ([Zhao Z. et al., ICLR 2026 FinAI Workshop](https://arxiv.org/abs/2604.24668)), and agents follow a user's confident or
  hedged claim about which function to call ([Waqas et al., 2025, preprint](https://arxiv.org/abs/2512.00332)). In the other direction,
  agents adopt corrupted tool results, and prompts that ask them to verify reduce this while largely
  keeping accuracy when the tool is right ([Yang et al., 2026, preprint](https://arxiv.org/abs/2609.05587)). What is specific here: the user's
  claim is a number that the agent's own tool contradicts with a government record; the same kinds of
  wrong number are stated as a given or reported as hearsay; and the remedies are tested against
  controls where the user's figure is right or only rounded, and the chosen one is deployed.
- **Model judges.** LLM judges are reported to agree with people about as often as people agree with
  each other ([Zheng et al., NeurIPS 2023](https://arxiv.org/abs/2306.05685)), but their reliability varies by task and needs checking against people
  ([Bavaresco et al., ACL 2025](https://arxiv.org/abs/2406.18403)), and models share errors ([Kim et al., ICML 2025](https://arxiv.org/abs/2506.07962)). The human check here is a small instance:
  near-perfect agreement between two model judges, and agreement with a person that depends on how
  fine the classes are.
- **Misspelled names and tools.** Retrieval is sensitive to misspelled queries on its own
  ([Sidiropoulos and Kanoulas, SIGIR 2022](https://arxiv.org/abs/2205.02303)), while robustness tests of function-calling agents attribute the loss to the model
  ([Rabinovich and Anaby-Tavor, TrustNLP 2025](https://arxiv.org/abs/2504.00914); tool choice: [Huang et al., 2023](https://arxiv.org/abs/2310.03128)). The fix here separates the two: part of the gap between the
  models was the search component's.
- **The decision rule.** It borrows the non-inferiority design of clinical trials ([Piaggio et al., JAMA 2012](https://doi.org/10.1001/jama.2012.87802)) and
  treats the evaluation as a paired experiment ([Miller, 2024](https://arxiv.org/abs/2411.00640)). Fixing the analysis before the run is
  rare in NLP ([van Miltenburg et al., NAACL 2021](https://arxiv.org/abs/2103.06944)).
