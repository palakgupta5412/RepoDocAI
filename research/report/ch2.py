from dsl import *

BLOCKS = [
    H1('CHAPTER 2: OBJECTIVES'),
    P('This chapter states what the project set out to achieve, the questions the experiments were designed to answer, and the boundaries within which the objectives apply. The objectives are written so that each of them can be checked against a measurement or an artefact of the project.'),

    H2('2.1 Objectives of the Project'),
    P('The objectives of the project RepoDoc AI are as follows:'),
    UL([
        'To develop a web-based system that generates a README, a user manual and a maintenance audit for a public GitHub repository from its link alone.',
        'To replace the arbitrary file snippets of the original system with deterministic, source-located evidence extracted from Python, JavaScript and TypeScript code, package manifests and environment files.',
        'To design a compact inventory of all public functions, classes and routes so that the language model can see the whole public surface of a repository within a small context budget.',
        'To select the remaining evidence under a configurable byte budget with priorities that depend on the requested document type.',
        'To check every generated document against the repository and to report invented file paths and line references to the user at run time.',
        'To make the system independent of a single language model provider, with support for several keys and automatic fallback when a key is rate limited.',
        'To evaluate the new system against the original system on real public repositories using measurements that can be verified against the repository, together with an order-swapped judgement of readability.',
        'To measure how the quality of the generated documents changes with the context budget, and what the improvement costs in tokens and time.',
    ]),

    H2('2.2 Research Questions'),
    P('The evaluation is organised around four research questions.'),
    UL([
        '{b}RQ1 (completeness):{/b} Does a public interface inventory combined with structured evidence increase the share of the repository’s public functions, classes and environment variables that the generated document names?',
        '{b}RQ2 (grounding):{/b} Does structured evidence reduce the number of invented file paths and unverifiable commands in the generated documents?',
        '{b}RQ3 (cost and budget):{/b} What does the improvement cost in tokens, money and time, and how does completeness change as the context budget grows?',
        '{b}RQ4 (readability):{/b} How does an independent judge model rate the clarity, readability, conciseness, richness and structure of the new documents compared with the original ones?',
    ]),
    P('The first two questions ask whether the new method helps, the third asks what it costs, and the fourth asks whether anything is lost. Including the fourth question was a deliberate decision: an improvement in completeness that came with a loss in readability would be a trade-off, and the report should state it rather than hide it.'),

    H2('2.3 Scope of the Objectives'),
    P('The objectives apply within a deliberately limited scope. The system works on public GitHub repositories only and reads them through a shallow clone; it never executes repository code, installs dependencies or runs the commands it writes about. Python files are analysed with a real parser, whereas JavaScript and TypeScript files are analysed lexically, so the structural support for those languages is weaker. Files in other languages are listed in the file tree but contribute no evidence.'),
    P('The evaluation covers the README and user manual modes on eight repositories, four in Python and four in JavaScript. The maintenance audit mode is implemented and available in the application, but it is not evaluated, because the complete set of defects of a repository is unknown and so recall cannot be measured objectively. The system does not provide incremental updates, architecture diagrams or an embedding-based retriever. These capabilities are discussed in Chapter 3 as features of related systems and in Chapter 6 as future work.'),
]
