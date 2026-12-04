// Study guide content, part 4: speaking script, cheat sheet, Q&A.
const { h1, h2, h3, p, bul, num, code, box, table, pb } = require('./dsl');
const D = require('./dsl');
D.cheat = (left, right) => ({ type: 'cheat', left, right });
const cheat = D.cheat;

function slide(n, title, onScreen, say, ifAsked, secs) {
  return [
    h3(`Slide ${n}: ${title}   (about ${secs} seconds)`),
    p(`**On the slide:** ${onScreen}`),
    box('say', 'SAY', say),
    p(`**If asked:** ${ifAsked}`),
  ];
}

module.exports = [
  h1('Part 10: Slide-by-slide speaking script'),
  p('The deck has 15 slides. Speak slowly. The script below is written the way you would say it out loud, in simple sentences. You do not need to memorise it word for word: learn the **bold idea** of each slide and use the sentences as a guide.'),
  box('def', 'Timing plan', [
    '**Full version: about 13–14 minutes** (all 15 slides).',
    '**Short version: about 6 minutes**, because the audience has seen the project in earlier progress reviews. Say the opening line “You have seen the idea in earlier reviews, so today I will focus on what changed and what we proved”, then show only slides **1, 5, 6, 8, 11, 12, 14 and 15** and mention slides 2, 3 and 4 in one sentence each. Stop for questions after slide 15.',
  ]),
  box('warn', 'Before you start', ['Have the cheat sheet (Part 11) next to you. Fill in your enrollment number and guide name on slides 1 and 15. Open the live app in advance (the hosted server can take about a minute to wake up).']),

  ...slide(1, 'Cover', 'Title RepoDoc AI, your name, enrollment number, college.', [
    '“Good morning. I am Palak Gupta, enrollment number [your number], from the Department of Information Technology. My minor project is **RepoDoc AI**: a system that reads a public GitHub project and automatically writes its documentation. You have seen earlier versions in my progress reviews, so today I will focus on what we improved and what we measured.”',
  ], '“What does the name mean?” — Repo is short for repository (a project folder); Doc is documentation; AI is the language model that writes the text.', 30),

  ...slide(2, 'The problem and our idea', 'Three problems on the left; three modes (README, user manual, maintenance audit) on the right.', [
    '“The problem is simple. Many projects have a missing or outdated README. A README alone cannot teach a new person how to set a project up. And if you ask an AI chat tool to write one, you must first explain the whole project, and it still forgets things like settings and functions.”',
    '“Our idea: paste a link, pick a mode, and get the document. The README gives an overview. The user manual gives step-by-step setup. The maintenance audit lists what the project is missing.”',
  ], '“Why three modes?” — Because different readers need different documents: a visitor, a developer who wants to run it, and a maintainer who wants to improve it.', 50),

  ...slide(3, 'Project progress: all stages complete', 'Six cards: baseline application, structured evidence, API inventory and grounding, provider layer, benchmark, research paper.', [
    '“This slide shows the progress, in six stages. Stage one was the original application. Stages two and three are the real technical improvements: reading the code properly and adding an inventory of all public functions, with a checker. Stage four made the app work with different AI providers, because our free quota ran out during the experiments. Stage five is the measurement on eight real projects, and stage six is the research paper and report. Everything is complete, with ten passing automated tests.”',
  ], '“What is “structured evidence”?” — Facts we extract with rules, each with its file and line numbers, instead of random file snippets.', 45),

  ...slide(4, 'Features', 'Eight feature cards.', [
    '“These are the features. Three user-facing modes, and five engineering features that make the output trustworthy: code analysis using Python’s syntax tree, an inventory of every public name, a grounding report that checks file names, a provider layer with key fallback, and a cache with measurements. I will explain the main ones on the next slide.”',
  ], '“What is grounding?” — Making sure the document is tied to real facts: every file name and line number the AI mentions is checked against the repository.', 25),

  ...slide(5, 'How it works', 'A 7-box flow: link and mode → shallow clone → deterministic analysis → inventory and selection → grounded prompt → one AI call → document and report; stack box.', [
    '“Here is how one request flows. The user gives a link and a mode. We download the latest version of the project, read-only; we never run its code. Then comes the key step: **deterministic analysis**. This means plain code, not AI, reads the files with fixed rules. For Python we use Python’s own syntax tree to list every function, class and route exactly. For JavaScript we read the package file for scripts and use patterns for exported names. We also collect the names of environment variables, never their values.”',
    '“From these facts we build two things: an **inventory**, which is a short list of every public function name, and a ranked selection of the most useful evidence that fits a size limit. We put them in a strict prompt that says: use only these facts, cite the file and line, and say ‘not established’ if you do not know. The AI is called once. Finally our checker verifies that the file names in the answer really exist, and the user sees the document with a measurement panel.”',
  ], '“What is deterministic?” — Same input always gives the same output; no AI is guessing. “How do you read Python code?” — With Python’s built-in ast module, which gives a tree of the file’s functions and classes.', 90),

  ...slide(6, 'What we improved over the original', 'Table: aspect, original system, RepoDoc AI v2.', [
    '“The original showed the AI only five snippets of about fifteen hundred characters, picked by file name. The manual and audit modes got no code at all, nothing told the AI what functions existed, and nothing checked the answer. In version two we read the whole project properly, give every mode evidence, add the inventory of public names, select evidence by importance under a fixed budget, parse environment variable names, check the answer, and support several AI providers and keys. The model itself did not change. Only the evidence changed.”',
  ], '“Which change mattered most?” — The inventory of public names; it is what pushed coverage from 19% to 54%.', 60),

  ...slide(7, 'Experiment design', 'Three cards: 8 repositories, 2 modes, 2 methods; list of how we measured.', [
    '“To prove it, we ran a controlled experiment. We took eight real public projects, four in Python and four in JavaScript, each fixed to an exact version. For each we generated a README and a manual with the original and with the new system, using the **same AI model**, so the only difference is the evidence. We measured things the computer can check: for example, ‘how many of the project’s real public functions does the README name?’ We extracted those real facts separately from the whole project. We also asked a second AI from a different company to judge readability, twice with the order swapped, so it does not favour the first one.”',
  ], '“Why a different judge model?” — AI judges tend to prefer their own style and the first answer shown. A different company’s model and swapped order reduce that.', 55),

  ...slide(8, 'Results: completeness and grounding', 'Four stat cards: 19%→54%, 16%→46%, 32%→100%, 2.6→0.8.', [
    '“These are the main results. **API coverage**, which I call interface coverage, means: of the project’s real public functions and classes, what percentage does the document mention? The README went from 19 percent to 54 percent, better on all eight projects, and the confidence interval is clearly above zero. The manual went from 16 to 46 percent. **Environment variable recall**, meaning how many required settings the manual names, went from about a third to one hundred percent. Invented file paths in the manual dropped from 2.6 to 0.8 per document, although that one is suggestive, not proven. And the cost per document did not change: about one cent. The AI reads more, but it writes the same amount, and writing is what costs money.”',
  ], '“What is a confidence interval?” — A range showing how sure we are; if it does not include zero, the improvement is unlikely to be luck. “Percent or percentage points?” — +35 percentage points (19 to 54); that is about 2.8 times.', 75),

  ...slide(9, 'API coverage on every repository', 'Bar chart: original (grey) vs v2 (orange) for each of the 8 projects.', [
    '“This chart shows each project separately. The orange bar, the new system, is higher on all eight. On Python projects coverage rose from 23 to 72 percent; on JavaScript from 15 to 37. The gain is smaller for JavaScript because Python has a real parser, while for JavaScript we use patterns, which can miss some names.”',
  ], '“Why axios and proshop_mern are low?” — They have very large public surfaces (131 and 127 names) and the inventory has a fixed share of the budget; we list this as a hypothesis, not tested.', 30),

  ...slide(10, 'More context is not always better', 'Line chart of coverage versus budget (2, 4, 8, 12 KB) with the original as a flat line.', [
    '“Here we changed how much evidence the AI sees. Coverage rises quickly until about four kilobytes and then flattens: 47, 65, 68 and 67 percent. Even the smallest setting, which uses about the same input as the original, doubles the original’s coverage. So **what you show matters more than how much you show**. This also agrees with research on long inputs showing that models do not use very long contexts well.”',
  ], '“Why does it flatten?” — Once all public names and the key evidence are included, extra text adds little new.', 40),

  ...slide(11, 'The honest trade-off', 'Judge score bar charts for README and manual; note about shorter documents.', [
    '“Now the honest part. The judge AI preferred the original’s writing on readability and richness: 8.3 versus 6.3 for the README. Our documents are shorter, with fewer headings and code blocks, because our prompt forces citations and honesty and forbids invented content. So we gained truthfulness and completeness, but lost some polish. We report this openly. Our next step is a prompt that keeps the facts but asks for richer structure, and we would tune it on separate repositories.”',
  ], '“Does this make your system worse?” — On completeness and grounding no; on style yes. It is a trade-off. AI judges also like longer text, which exaggerates the gap.', 50),

  ...slide(12, 'Design comparison with RepoDoc', 'Table: dimension, RepoDoc, RepoDoc AI.', [
    '“Our reference paper is called RepoDoc, from Sun Yat-sen University, 2026. It builds a **knowledge graph** of the code, which is a map of which function calls which. It groups the code into modules using an AI, uses AI agents to write a full documentation website with diagrams, and can update only the parts affected by a code change. It spends about 780 thousand tokens and about twenty minutes per repository. Our system takes a different design point: one cheap call, one document, about six thousand tokens. We adapted its measurements, coverage, document size and the five-dimension judge, but we did not copy its method, and we do not claim to beat it. Its knowledge graph, diagrams and incremental updates remain things we do not have.”',
  ], '“Why didn’t you improve RepoDoc’s numbers?” — See Part 8: different product class, scale and cost, and our quota limits; we improved the same kinds of metrics against our own baseline and say clearly that results are not comparable.', 80),

  ...slide(13, 'Comparison with other approaches', 'Table: RepoAgent, CodeWiki, RepoDoc, RepoDoc AI with output scale, tokens, time, incremental.', [
    '“This table puts the scale in perspective. The related tools, from RepoDoc’s own paper, spend between about three-quarters of a million and five million tokens, and between twenty minutes and five hours per repository, because they produce much larger outputs. Ours spends about six thousand tokens for one document. This is not a claim that we are better; the tasks are different. It shows that the lightweight end of the design space is different by orders of magnitude and deserves its own evaluation.”',
  ], '“Is that fair?” — No, and the slide says so in the footnote: different model, different task size, so it is context, not a head-to-head result.', 30),

  ...slide(14, 'Limitations and future work', 'Two cards: limitations and future work.', [
    '“Limitations: it is a small study, eight repositories and one run each, with one generator model. The main metric rewards naming things the prompt supplied, so it shows mention, not deep understanding. We used one judge model and no human check, and we did not evaluate the audit mode. Future work: a presentation-aware prompt, a real parser for JavaScript, a retrieval-based question-answering metric like RepoDoc’s, architecture diagrams and incremental updates, and ideally a direct comparison by running RepoDoc’s released code on a few small projects.”',
  ], '“Why only eight repositories?” — Free AI quota limits; the study design and scripts scale to more.', 45),

  ...slide(15, 'Conclusion', 'Three result cards and thank-you.', [
    '“To conclude: we did not make the AI smarter; we gave it better evidence, and we measured it. A complete list of public names plus ranked evidence raised README coverage by 35 points and made the manual name every setting, at the same cost of about one cent per document. The price is plainer writing, which we report honestly. Thank you. I am happy to take questions.”',
  ], 'Use the cheat sheet (Part 11) and the Q&A (Part 12).', 30),

  pb(),
  h1('Part 11: One-page cheat sheet'),
  cheat([
    { title: 'WHAT IT IS', lines: ['Web app: paste a public GitHub link → README, user manual or maintenance audit. React + FastAPI (Python); AI via Gemini or Groq.'] },
    { title: 'CORE IDEA', lines: ['Code (no AI) finds the facts; AI only writes sentences from them. “We did not make the AI smarter; we made the evidence better, and we measured it.”'] },
    { title: 'THE PIPELINE (code)', lines: ['1 shallow clone (read-only)  2 os.walk + ast (Python), json (package.json), regex (JS), env NAMES only  3 evidence units {path, lines, kind, text}  4 inventory = names of all public functions/classes/routes (30% of budget)  5 ranked selection, 2 passes, 12,000-byte budget  6 grounded prompt  7 ONE AI call (key fallback + pacing)  8 checker for paths/citations  9 metrics panel'] },
    { title: 'ORIGINAL (baseline)', lines: ['5 snippets × 1,500 chars picked by file name, 2,000-char cap; manual/audit got no code; no inventory; no check; one key.'] },
    { title: 'WHAT WE IMPROVED', lines: ['Real code reading • public-name inventory (biggest win) • evidence in every mode • budgeted ranked selection • env-var parsing • grounded prompt • path/citation checker • provider layer • measurement'] },
    { title: 'EXPERIMENT', lines: ['8 pinned repos (4 Python, 4 JS) × README + manual × old vs new, SAME model (gpt-oss-120b), judge Qwen3.8-27B (both orders), 95% bootstrap intervals (4,000 resamples).'] },
  ], [
    { title: 'RESULTS (old → new)', lines: ['README coverage 19.1% → 54.4% (+35.3 points, 8/8 repos, CI 23.9–47.2)', 'Manual coverage 15.9% → 46.0%', 'Manual env-var recall 31.9% → 100%', 'Invented paths/manual 2.6 → 0.8 (suggestive)', 'Cost ≈ $0.01 either way (input 1K→3.5K, output same)', 'Budget: coverage saturates at 4–8 KB (47→66→69→67%)', 'Python coverage 23→72%, JavaScript 15→37%', 'NOT improved: script recall; judge prefers original’s readability (8.3 vs 6.3) and richness'] },
    { title: 'METRIC IN ONE LINE', lines: ['Coverage = real public names mentioned ÷ real public names (whole words). Recall = same for settings/scripts. Validity = valid ÷ checkable (paths, commands). Judge = 0–10 for clarity, readability, conciseness, richness, structure.'] },
    { title: 'REFERENCE: RepoDoc (Xu et al., 2026)', lines: ['Knowledge graph (3 node types, 7 edge types); AI clustering (K=5/3, 4,096-token threshold); agents (orchestrator, skills, tools); Mermaid diagrams; incremental update via graph search + Kahn’s sort. ~780K tokens & ~20 min per repo; 24 repos, 8 languages; metrics: Coverage, Doc Information, Completeness@10, TQS, Update Recall, time/tokens/cost.'] },
    { title: 'WHY NOT “IMPROVE RepoDoc”', lines: ['Different product class (graph+agents vs one cheap call); their benchmark is 24 repos × heavy cost, our free quota was 20 requests/day or ~200K tokens/day; we adapted their metrics and improved against OUR baseline; results are NOT comparable (53% vs 54% are different setups).'] },
    { title: 'HONEST LIMITS', lines: ['8 repos, 1 run, 1 model; coverage = mention not understanding; JS only regex; audit mode not evaluated; judge not human-checked; timing too small to claim speed.'] },
    { title: 'GOLDEN ANSWER', lines: ['“It is an engineering contribution with a measured trade-off: more complete and better grounded at the same cost, but plainer. Direct comparison with RepoDoc is future work.”'] },
  ]),

  pb(),
  h1('Part 12: Questions you may be asked (with answers)'),
  p('Answers are short on purpose. Say them in your own words.'),
  box('warn', 'Last advice', ['If you do not know an answer, say: “I did not evaluate that in this project; it is part of our future work.” That is an honest and acceptable answer. Do not guess numbers: use the cheat sheet.']),
  ...[
    ['What exactly is your contribution?', 'A better way of choosing the evidence given to the AI: an inventory of all public names plus ranked, budgeted evidence, with a checker; and a measured evaluation that shows the gain and the trade-off.'],
    ['What is “deterministic analysis”? How is it coded?', 'Ordinary code with fixed rules: os.walk visits files in sorted order; Python’s ast module gives a syntax tree from which we read functions, classes and routes; json.loads reads package.json scripts; regular expressions find environment variable names and JavaScript exports. The same input always gives the same output, and no AI is used.'],
    ['What is a syntax tree?', 'A tree that describes the structure of a program: a module containing functions and classes. Python can generate it with ast.parse, so we can list functions exactly instead of guessing.'],
    ['Why not just give the AI the whole repository?', 'It is too long and expensive, and research shows models use very long inputs unevenly. Our budget experiment also shows coverage stops improving after about 4–8 KB.'],
    ['What is the inventory and why does it work?', 'A names-only list of every public function, class and route. Names cost a few bytes, so the AI sees the entire public surface cheaply and mentions more of it.'],
    ['How do you stop the AI from inventing things?', 'Three ways: it is given real facts; the prompt says to cite file:line and to write “Not established” when unsure; and a checker verifies the file names it mentions. This reduces invention, but cannot guarantee that every sentence is true.'],
    ['What is “API coverage”?', 'The percentage of the project’s real public functions and classes that the document names. Example: 22 real names, 16 mentioned = 72.7%.'],
    ['Is mentioning a name the same as understanding it?', 'No. We state this limitation: coverage measures mention, not depth. That is why we also report checks on paths, commands and settings, and a judge.'],
    ['Why did the judge prefer the original?', 'Our documents are shorter with fewer headings and code blocks because the prompt is stricter. AI judges also tend to favour longer text. The fix is a prompt that asks for richer structure while keeping the facts.'],
    ['Is the improvement statistically significant?', 'For coverage and environment variable recall the 95% intervals do not include zero. For path and command validity they do, so those are suggestive only. With 8 repositories we call it direction and size, not formal proof.'],
    ['What is a bootstrap confidence interval?', 'We resample the 8 per-repository differences at random with repetition 4,000 times, average each time, and take the middle 95% of those averages.'],
    ['Percent versus percentage points?', '19% → 54% is +35 percentage points, and about 2.8 times. RepoDoc’s “+32.5%” is a relative improvement (53.13 vs 40.09), so the two numbers cannot be compared directly.'],
    ['What is RepoDoc and why is it your reference?', 'A 2026 paper that builds a knowledge graph of the code, clusters modules, uses agents to write a full documentation site with diagrams and updates incrementally. It is the most recent work on the same task and it defined the measurements we adapted (coverage, document size, five-dimension judge, tokens/time/cost).'],
    ['Why didn’t you improve RepoDoc’s parameters?', 'Because it is a different class of system with a heavy cost (about 780K tokens and 20 minutes per repository on 24 repositories); our free AI quotas could not run that; we adapted its metrics and improved the same kinds of metrics against our own baseline, and we do not claim comparability. A direct comparison on a few small repositories is future work.'],
    ['What parameters of RepoDoc did you not use?', 'Completeness@K (needs embeddings and questions) and Update Recall (needs incremental updates). We also do not count cross-references or diagrams.'],
    ['What is a knowledge graph?', 'A map of facts as dots and lines, for example “function A calls function B”. RepoDoc builds one for the code and uses it to find related code and to update only affected documents.'],
    ['What do the settings mean (temperature, tokens, budget)?', 'Temperature is the randomness of the AI (we used 0.3, steady). Tokens are the units of text charged by the provider. The budget is how many bytes of evidence we allow in the prompt (12,000 by default).'],
    ['Which AI models did you use and why?', 'Generator gpt-oss-120b (open model) through Groq, because the free Gemini quota ended; judge Qwen3.8-27B from a different company to reduce self-preference. Old and new used the same generator.'],
    ['How do you handle rate limits?', 'We built a provider layer: several API keys, automatic switching when a key is limited, and pacing based on an estimated token count per minute. Failed attempts are never saved as results.'],
    ['Is it safe? Could a malicious repository attack you?', 'We only read files, never run code; the clone is shallow and deleted; limits on size and count; environment variable values are never read; the prompt treats repository text as untrusted. We have not tested against deliberately hostile repositories, which is future work.'],
    ['Does it work for private repositories or other languages?', 'No: public GitHub repositories only. Python is analysed with a real parser; JavaScript/TypeScript with patterns; other languages contribute only to the file tree.'],
    ['What about the audit mode?', 'It is implemented and works, but not evaluated, because the complete set of real defects of a repository is unknown, so recall cannot be measured objectively.'],
    ['Why is the first request slow when deployed?', 'The free hosting puts idle servers to sleep; the first request wakes it (about 70 seconds). Our page pings the server on load to hide this.'],
    ['What would you do next?', 'Direct comparison with RepoDoc’s released code on small repositories; a retrieval-based question metric; a presentation-aware prompt; real JavaScript parsing; diagrams and incremental updates.'],
    ['What did you learn?', 'That the choice of evidence matters more than the amount, that you must define metrics you can verify, and that reporting a trade-off honestly is part of good research.'],
  ].flatMap(([q, a]) => [box('q', 'Q: ' + q, ['A: ' + a])]),
];
