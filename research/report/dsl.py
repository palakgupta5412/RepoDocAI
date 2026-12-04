"""Tiny content DSL for the report. Text markup: {b}bold{/b}, {i}italic{/i}, {code}monospace{/code}; citations: [[key]]."""


def H1(t):
    return ('h1', t)


def H2(t):
    return ('h2', t)


def H3(t):
    return ('h3', t)


def P(t):
    return ('p', t)


def UL(items):
    return ('ul', items)


def OL(items):
    return ('ol', items)


def FIG(num, file, width, caption):
    return ('fig', num, file, width, caption)


def TBL(num, caption, header, rows, widths, font=20):
    return ('tbl', num, caption, header, rows, widths, font)


def EQ(text, label):
    return ('eq', text, label)


def CODE(lines):
    return ('code', lines)


# citation keys in a stable order of definition; numbering is assigned by first appearance in the text
REFS = {
    'repodoc': ('D. Xu, M. Liu, X. Wang, J. Zhong, and Z. Zheng, “RepoDoc: A knowledge graph-based framework to automatic documentation generation and incremental updates,” ', 'arXiv preprint arXiv:2604.26523', ', 2026.'),
    'repoagent': ('Q. Luo et al., “RepoAgent: An LLM-powered open-source framework for repository-level code documentation generation,” ', 'arXiv preprint arXiv:2402.16667', ', 2024.'),
    'codewiki': ('A. N. Hoang, M. Le-Anh, B. Le, and N. D. Q. Bui, “CodeWiki: Evaluating AI’s ability to generate holistic documentation for large-scale codebases,” ', 'arXiv preprint arXiv:2510.24428', ', 2025.'),
    'repocoder': ('F. Zhang et al., “RepoCoder: Repository-level code completion through iterative retrieval and generation,” ', 'arXiv preprint arXiv:2303.12570', ', 2023.'),
    'rag': ('P. Lewis et al., “Retrieval-augmented generation for knowledge-intensive NLP tasks,” ', 'arXiv preprint arXiv:2005.11401', ', 2020.'),
    'lost': ('N. F. Liu, K. Lin, J. Hewitt, A. Paranjape, M. Bevilacqua, F. Petroni, and P. Liang, “Lost in the middle: How language models use long contexts,” ', 'arXiv preprint arXiv:2307.03172', ', 2023.'),
    'codex': ('M. Chen et al., “Evaluating large language models trained on code,” ', 'arXiv preprint arXiv:2107.03374', ', 2021.'),
    'ragas': ('S. Es, J. James, L. Espinosa-Anke, and S. Schockaert, “Ragas: Automated evaluation of retrieval augmented generation,” ', 'arXiv preprint arXiv:2309.15217', ', 2023.'),
    'swd': ('X. Wang, R. Hu, C. Gao, P. Gao, and C. Peng, “Evaluating repository-level software documentation via question answering and feature-driven development,” ', 'arXiv preprint arXiv:2604.06793', ', 2026.'),
    'saleh': ('A. Saleh, T. W. Tesfay, P. T. Nguyen, J. Di Rocco, M. U. Zeshan, and D. Di Ruscio, “The illusion of agentic complexity in README.md generation: Evaluating single-agent vs. multi-agent RAG systems,” ', 'arXiv preprint arXiv:2606.30524', ', 2026.'),
    'judge': ('L. Zheng et al., “Judging LLM-as-a-judge with MT-Bench and Chatbot Arena,” ', 'arXiv preprint arXiv:2306.05685', ', 2023.'),
    'inject': ('K. Greshake, S. Abdelnabi, S. Mishra, C. Endres, T. Holz, and M. Fritz, “Not what you’ve signed up for: Compromising real-world LLM-integrated applications with indirect prompt injection,” ', 'arXiv preprint arXiv:2302.12173', ', 2023.'),
    'gptoss': ('OpenAI, “gpt-oss-120b and gpt-oss-20b model card,” ', 'arXiv preprint arXiv:2508.10925', ', 2025.'),
    'bootstrap': ('B. Efron, “Bootstrap methods: Another look at the jackknife,” ', 'The Annals of Statistics', ', vol. 7, no. 1, pp. 1–26, 1979.'),
    'pyast': ('Python Software Foundation, “ast — Abstract syntax trees,” ', 'Python 3 Documentation', ', https://docs.python.org/3/library/ast.html.'),
}
