# Master Charter v1.1: requirement-by-requirement status

Snapshot: 2026-12-06 (v0.4, commit on `main`), prepared for the 11 December initial release.
Legend: **Implemented**, **Partial** (works, with stated gaps), **Missing**.
"Tested" means an automated test exists and passes (see `docs/test-logs/`). Nothing here claims educational validation.

## §0–2 Instructions, mission, scientific integrity
| Requirement | Status | Evidence / gap |
|---|---|---|
| Functional application, not a mockup or chatbot | Implemented | Django app, 5 academies, persistent records; tested end to end |
| No fabricated studies, citations, statistics, grade equivalents | Implemented | No citations shown to users; no grade-equivalents or percentiles anywhere (tested wording in placement) |
| Content labelled unverified until reviewed | Implemented | Every module carries `STATUS = "unreviewed-original"`; banner "Content is original and still awaiting expert review" |
| Auditable, versioned **evidence registry** (records with DOI/URL, reviewer, dates) | **Missing** | Not built. Content carries version strings and source labels only. Needs a registry model and a curator workflow |
| Per-item objective IDs, answer/rubric version, validation status | Partial | Items have stable IDs, skill/objective, content version, status; no per-item validation record |

## §3 Product architecture
| Requirement | Status | Evidence / gap |
|---|---|---|
| One parent account, multiple independent children, 5 modules | Implemented | Tested profile isolation |
| Room for a 6th subject without redesign | Partial | Shared attempt/mastery/review/curriculum services; adding a subject still needs views and templates |
| Shared services: curriculum graph, instruction, memory, engagement, assessment, profiles, dashboard | Implemented | `domain/curriculum.py`, `domain/mastery.py`, `domain/review.py`, `learning/services.py`, banks, dashboard |
| Evidence/content validation registry service | Missing | See §2 |
| Deterministic scoring separate from explanations/UI | Implemented | Framework-free `domain/` scoring; no AI |

## §4 Profiles and placement
| Requirement | Status | Evidence / gap |
|---|---|---|
| Profile records age, grade, subject placements, history, hints, attempts | Implemented | `LearnerProfile`, `Attempt`, `Placement` |
| Subject levels independent of age/grade | Implemented | Separate maths band, reading band, Arabic level |
| Brief adaptive placement, provisional, with confidence/coverage | Implemented | Maths, reading, Arabic, English grammar: 2 items per grade, step up/down across Grades 1–6, max 8 per subject; result labelled provisional with items, grades sampled and confidence (never "high"); tested |
| Placement never blocks learning; can defer | Implemented | Skippable |
| Arabic placement samples listening | Missing | No listening items yet |

## §5 Personalisation (family hypotheses)
| Requirement | Status | Evidence / gap |
|---|---|---|
| Oldest: scores, personal records, untimed challenges, advancing work | Implemented | Unit and topic test-out, untimed maths challenge sets with personal bests (separate from XP), parent-approved move-up-early |
| Middle: evidence finding, retry same question after error | Implemented | Reading evidence selection, return-to-paragraph retry |
| Youngest: demonstration first, small steps, visuals | Implemented | Worked examples, number lines, ten-frames, short steps |
| Validated against observed behaviour | Missing | Requires real use (after clearance) |

## §6 Curriculum strategy and sourcing
| Requirement | Status | Evidence / gap |
|---|---|---|
| Grade 1–6 scope and sequence per subject | Implemented | `docs/CURRICULUM.md` (generated); every item in a unit; structure tested |
| Official sources obtained and verified (Jordan MoE/NCCD, Cambridge, Singapore MOE) | **Missing** | Alignment is by outcome and sequence from general knowledge; no source documents verified; no textbook text copied |
| Cross-mapping, licensing records | Missing | Needs the evidence registry |

## §7 Evidence-based instruction and adaptation
| Requirement | Status | Evidence / gap |
|---|---|---|
| Explicit instruction, worked examples, guided practice, fading hints | Implemented | Maths (3 hints, worked solutions), grammar topics (rule + examples), writing models |
| Independent application, error diagnosis, targeted remediation | Implemented | Misconception codes with remediation links (maths); practice→check phases |
| Learning and assessment modes separated; hints never count | Implemented | Tested: assisted attempts never credited |
| Interleaving once foundations are secure | Partial | Review queue mixes topics; no deliberate interleaved practice sets |
| Self-explanation, metacognition | Missing | Not implemented |

## §8 Memory and retention
| Requirement | Status | Evidence / gap |
|---|---|---|
| Spaced review 1/3/7/14/30/90, bounded queue | Implemented | Tested |
| Recall attempt before reveal | Implemented | Tested |
| Production, not only recognition | Partial | Maths typed answers, writing, Arabic sentence writing; vocabulary cards mostly recognition |
| Adapts to recall quality and hint use | Partial | Success/failure and stage; hint use affects mastery but not interval length |

## §9 Engagement
| Requirement | Status | Evidence / gap |
|---|---|---|
| XP separate from mastery; no streak punishment, timers, rankings, mini-games | Implemented | Tested separation; none of the excluded mechanics exist |
| Meaningful choices, personal bests, characters, quests | Partial | Learning maps, badges, cheers; no characters or quests; personal bests in progress |
| Literature review on motivation | Missing | Not done (no citations claimed) |

## §10 Mathematics
| Requirement | Status | Evidence / gap |
|---|---|---|
| Scope: number, fractions, decimals, %, ratio, measurement, geometry, algebra, data, probability | Implemented | 104 skills, 75 units, Grades 1–6 |
| Number theory, combinatorics, logic, proofs, contest enrichment | Partial / Missing | Factors, primes, squares only; no combinatorics, proofs or contest set yet |
| Visual models, why methods work, multiple strategies | Partial | 26 diagram types, explanations; multiple strategies only in some skills |
| Answers verified independently, equivalent forms accepted | Implemented | Tests recompute answers; checker accepts equivalent fractions/decimals |
| Prerequisite diagnosis and remediation | Implemented | Prerequisite graph, misconception remediation links |
| Advance beyond grade on demonstrated readiness | Implemented | Adaptive placement, unit test-out (provisional until confirmed), prerequisite safety (missed lower-grade prerequisites recommended first), level-up |
| Engine compatibility (ilp_core) | Implemented | Checks restored: integrity, runtime, 414-test engine suite at startup (`docs/DEVIATIONS.md`) |

## §11 English Reading
| Requirement | Status | Evidence / gap |
|---|---|---|
| Fiction and informational, age-appropriate, interests | Implemented | 600 passages, 100 per grade, many genres and themes |
| Skills from literal to synthesis | Implemented / Partial | 16 skill types; cross-text synthesis limited ("compare") |
| Evidence citing, return and retry, novel passage transfer | Implemented | Tested |
| Answer keys verified against passages | Partial | Automated checks for structure and evidence; independent review of 90 passages plus full Grade 5 review |

## §12 Grammar and Creative Writing
| Requirement | Status | Evidence / gap |
|---|---|---|
| Micro-lesson loop with revision before the model | Implemented | 36 lessons; original and revision stored |
| Sentence-level targeted feedback | Implemented | Sentence-by-sentence notes (Check / Notice / Idea) without rewriting the child's text; creative strengths named; one technique with an off-topic example; draft-to-draft comparison; 30-sample calibration set with no false problems on strong samples |
| Grammar micro-skills drills | Implemented | 598 drills with mastery gate |
| Authentic annotated K–12 samples, grade-12 exemplars | Missing | Not sourced (rights) |
| Grading reliability vs reviewed samples | Missing | Calibration set being added; no human-rated reference set |
| No grade equivalence; dimensions tracked separately | **Founder-approved deviation (v0.5)** | Dimensions still tracked separately. In addition, at the founder's request, pieces of 100+ words get an *estimated* writing level (Grade 3-4 to College) from six traits, plus readability formulas shown separately as text complexity. Labelled as an estimate everywhere; not validated against human-marked samples; never used for mastery. See `docs/DEVIATIONS.md` |
| Writing beyond Grade 6 (founder goal: college level) | Implemented (v0.5) | Advanced track Grades 7-12 and College: 43 lessons (W37-W79), 420 drills, 36 new checks for sentence craft, paragraph development, essays, argument, style and sources; essays up to 6,000 characters; level-up and move-up-early continue to College |

## §13 Arabic
| Requirement | Status | Evidence / gap |
|---|---|---|
| MSA only; RTL; full harakat | Implemented | 72 texts, all strings pass the diacritics lint |
| Read-to-Me: speed, replay, tap-to-hear, honest sync fallback | Implemented | Best local MSA voice chosen and remembered; always speaks the vowelled text; sentence splitting for iOS; play/pause/replay sentence/tap word; word highlighting only when the browser reports word timing, else sentence highlighting with a note; voice-check panel (letters page); 17 JS tests |
| Accurate formal pronunciation verified | **Partial** | Depends on the device voice; no recorded human audio; needs reviewer verification |
| Vocabulary with definition and example | Implemented | 456 cards |
| Listening comprehension | Missing | Planned |
| Arabic-specific writing feedback | Partial | Sentence prompts with basic checks; no Arabic writing rubric validated against Jordanian standards |
| No microphone, recording or speech scoring | Implemented | Permissions-Policy denies microphone; no such APIs (tested) |

## §14 Chess
| Requirement | Status | Evidence / gap |
|---|---|---|
| Legal full games, bots with personalities and levels | Implemented | Perft-verified rules; 8 original opponents with portraits and personalities, unlocked in order (checked on the server); animated board with drag, move hints, sounds, move list, optional clocks |
| Lessons, puzzles, tactics review | Implemented | 45 lessons, 180 engine-verified puzzles, six stages |
| Coaching with grounded explanations in a non-interactive panel; off in assessment | Implemented | Engine-checked comments on important moves only (blunders, missed mates, good finds), arrow and danger-square highlights, take back and try again, post-game review of 3 key moments; off in assessment; coach tests verify every explanation against the rules engine |
| Dependable engine (e.g. Stockfish) | Deviation | Original engine; Stockfish (GPL) pending licence review |
| Draw rules, reliability tests | Implemented | 23 perft positions exact, 300-game fuzz test (hash, undo, FEN round-trip, all five game endings), bots always legal and within ~1 s, illegal FENs rejected; 6 engine bugs found and fixed. Search does not yet use repetition detection |
| Track recurring errors | Implemented | Error types recorded per learner; chess home lists recurring errors with a practice puzzle |

## §15 Assessment, grading, mastery
| Requirement | Status | Evidence / gap |
|---|---|---|
| State model with evidence; assisted vs independent; delayed checks | Implemented | Tested |
| Meaningful marks for the oldest; retakes separate | Partial | Scores per attempt stored; no marks view yet |
| Inter-rater agreement, reference samples | Missing | |

## §16 Parent dashboard
| Requirement | Status | Evidence / gap |
|---|---|---|
| Per-child placement, curriculum position, skills, evidence, writing history, independent vs assisted | Implemented | Dashboard; unknown shown as unknown (tested) |
| Learning efficiency metric (skills per productive hour) | Missing | |
| No sibling ranking or misleading bars | Implemented | |

## §17 Safety, privacy, accessibility
| Requirement | Status | Evidence / gap |
|---|---|---|
| Parent-controlled accounts, server-side authorisation, profile isolation | Implemented | Tested |
| Export, deletion, backups | Implemented | Tested; automatic backup on start |
| Login protection, session hardening, data persistence (WAL) | Implemented | Lockout after 5 failures/15 min, parent idle timeout, password change with validators, SQLite WAL + immediate transactions, verified backups, atomic restore (`docs/SECURITY_PRIVACY.md`) |
| No external AI, no microphone, secrets out of repo | Implemented | Refused at startup; tested |
| COPPA / child-privacy legal review | Missing | Required before any hosting or real data |
| Responsive, accessible, RTL, keyboard | Partial | Phone/tablet/laptop checked; keyboard shortcuts; screen reader untested |

## §18 Engineering
| Requirement | Status | Evidence / gap |
|---|---|---|
| Setup/run docs, env template, migrations, demo data, tests, README | Implemented | |
| Transactional attempts, resume without duplicate scores | Implemented | Idempotency keys; tested |
| No unexpected costs | Implemented | No paid services; local release |

## §19 Acceptance tests
| Area | Status |
|---|---|
| Profiles | Pass (automated) |
| Placement | Pass |
| Curriculum | Partial (structure passes; verified-source links missing) |
| Learning | Pass |
| Memory | Pass |
| Math | Pass |
| Reading | Pass |
| Writing | Pass (rule-based; not yet calibrated against human-rated samples) |
| Arabic | Pass for RTL, harakat, Read-to-Me controls, no microphone; pronunciation accuracy not verified |
| Chess | Pass |
| Engagement | Pass |
| Dashboard | Pass |
| Safety | Pass for isolation, export/delete, no recording; legal review missing |
| Reliability | Pass for resume without duplicates; network/audio fallbacks partially tested |
| Evidence | **Not met**: evidence registry and source verification missing |

## Biggest gaps after 11 December
1. Evidence registry and verified curriculum sources (§2, §6).
2. Qualified human content review, Arabic first.
3. Listening comprehension and validated Arabic writing rubric.
4. Writing grading reliability against human-rated samples.
5. Legal privacy review before hosting or real data.
