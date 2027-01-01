#!/usr/bin/env bash
# skill-patterns.sh: trigger regexes for skill injection (SKILL_PATTERNS).
#
# HAND-MAINTAINED. The regexes below are hand-tuned; do NOT overwrite this file
# wholesale. scripts/generate-skill-hooks.sh writes a DRAFT (skill-patterns.draft.sh)
# for NEW skills only; hand-merge new SKILL_PATTERNS entries from that draft into here.
# (--force regenerates in place from raw text and discards tuning; avoid it.)

declare -A SKILL_PATTERNS
declare -A SKILL_TIERS

# SKILL_NEGATIVE: suppression, checked only after SKILL_PATTERNS matches. A skill
# fires when the positive matches AND the negative does not. Optional; almost every
# skill should have no entry.
#
# This exists for ONE shape: a positive alternative that is legitimately
# language-neutral (`segfault`, `\.h\b`, `valgrind`) firing on a prompt that names a
# NEIGHBOURING language. ERE has no lookahead and the hook runs one grep per skill,
# so "X unless Y" is not expressible in the positive pattern.
#
# It is NOT the tool for a positive pattern that is merely too loose. Misfires such
# as `AuditControllerTest`, `Avatar.tsx`, `b-UI-lt-in`, "PostgreSQL repo", and
# worktree location mentions are cured by tightening the positive (word anchors,
# bounded gaps, a required intent verb), which beats an exclusion list that has to
# enumerate the world. Reach for a negative only when the excluded thing has an
# unambiguous name.
declare -A SKILL_NEGATIVE

# --- Tier 1: Methodology (process/approach skills) ---

SKILL_PATTERNS[ia-planning]='\bplan +(((the|this|our|a|an|how to|for) +){1,2}([a-z0-9-]+ +){0,3})?(implementation|features?|tasks?|sprints?|approach|phases?|changes?|refactor|migration)\b|break.?down.{0,40}\b(feature|task)\b|implementation.?plan|\b(create|make|need|start|write|draft|deepen|prepare|refine)\b +((a|an|the|this|our|existing|durable|implementation|multi-phase|migration|project|feature|release|sprint|rollout) +){0,5}plan\b|let.?s +plan\b|vertical.?slice|\b(record|plan|identify).{0,20}\barchitecture decisions.{0,20}\bbefore coding\b|\b(break|split|divide|decompose)\b.{0,30}\b(feature|task|migration|implementation)\b.{0,30}\b(phases|steps|tasks|slices)\b'
SKILL_TIERS[ia-planning]=1

# Intent-anchored symptoms: bare `crash(es)`, unbounded `why.*fail`, and
# `regression.?(test|fix)` fire on security-audit prose ("parser crashes"), review
# rubrics ("why it's wrong (concrete failure)"), and test-coverage reviews ("missing
# regression test"). Hence `debug\s` (skips `debugging/foo-crash.md` path lists);
# `why\s+<aux>` question form (rubric "why it's/why-real" lacks the aux); crash needs
# a subject/temporal anchor. Regression needs a break-symptom or an explicit repair
# verb, not a test-coverage mention. Plain groups only: PCRE `(?:...)` is not ERE.
SKILL_PATTERNS[ia-debugging]='debug(ging)?\s.{0,30}(error|bug|fail|crash|issue|broken|problem|trace|stack|regression)|fix\s+((the|this)\s+)?bug|why\s+(is|are|was|were|does|did|do|isn.t|doesn.t|won.t|can.t|would|might).{0,30}(fail|crash|broke|error|hang|wrong|null|undefined|throw|freeze|not.?work)|(server|service|app|process|function|test|page|binary|worker|browser|daemon|program|script|query|request|keeps?|still|randomly|intermittent|production|prod|deploy).{0,15}crash(ed|ing|es)?|crash(ed|ing|es).{0,25}(after|when|on.?start|in.?prod|randomly|intermittent|during|deploy|repeatedly|every)|troubleshoot|(analyz|read|paste|inspect|got|this|following).{0,15}stack.?trace|broken.?test|test.{0,10}broken|flaky.?test|regression.{0,15}(bug|broke|broken|fail|introduced|caused)|unexpected.?behav|\b(diagnos|investigat)[a-z]*.{0,30}\b(failure|regression|crash|error|bug|hang(s|ing)?|deadlocks?|freez(e|es|ing))\b|\b(fix|repair|resolve)\b.{0,20}\bregression\b|\b(requests?|calls?|workers?|quer(y|ies))\b.{0,20}\b(time[sd]? out|timing out)\b|\b(trace|triage|isolate)\b.{0,30}\b(assertion failure|intermittent failure|unhandled exception)\b'
SKILL_TIERS[ia-debugging]=1

# Review requests can start a clause or follow an explicit request verb.
# References to an earlier review or a repository named dual-review carry context.
SKILL_PATTERNS[ia-code-review]='(^|[.!?:;] +|\b(please|then|also|first|and) +|\b(can|could|would) (you|we) +|\b(need|want) (you to )?)((quickly|carefully|thoroughly|independently) +)?review(ing)? +((and|then) (fix|correct|repair) +)?((the|this|these|those|my|our|your|all|attached|pasted|proposed|pending|current|selected|new|latest|provided|touched|changed|updated|staged|unstaged|resulting|source|production|application|git|security|feature|branch) +){0,5}((fixes|changes|implementation|updates) (in|from|on) (the|this|these|our|my) +)?([a-z0-9-]+ +)?((code|codebase|prs?|diffs?|patch(es)?|pull requests?|merge requests?)\b|mrs?\b([.!?]*$| +([!#]?[0-9]|for |before |after |against )))|(^|[.!?:;] +|\b(please|then|also|first|and) +|\b(can|could|would) (you|we) +|\b(run|do|need|want|perform|start|request|(i|we)(.{1,3}d| would) like) (a |the )?)(review +(of|on) +((the|this|these|those|my|our|your|attached|pasted) +)?(code|codebase|prs?|diffs?|patch(es)?|pull requests?|merge requests?)\b|code[ -]+review\b($|[.!?:;]| +(\((read.only|review.only)|(of|for|on) +|((the|this|these|those|my|our|your|attached|pasted) +)?(code|codebase|prs?|mrs?|diffs?|patch(es)?|pull requests?|merge requests?)\b))|deep[ -]+review\b.{0,40}\b(code|codebase|modules?|prs?|diff|changes?|branch)\b)|\breviews? of (this|the|these|our) (code|prs?|diff|patch(es)?|branches?) (is|are) (needed|required)\b|\b(can|could|would) (you|we) check (this|the|these|our) (diff|patch(es)?|prs?|mrs?|pull request)\b|\baudit(ing)?.{0,20}\b(code|codebase|diff|changes)\b|\bcritiqu|\blook (over|through)\b.{0,20}\b((prs?|diff|patch(es)?|merge requests?|pull requests?)\b|(this|the|my|our|that|your|an?)\s+mrs?\b|mrs?\s*[!#]?[0-9])'
SKILL_TIERS[ia-code-review]=1

SKILL_PATTERNS[ia-simplifying-code]='\b(refactor|simplif[a-z]*|declutter|reduce.?complexity|remove.{0,40}ai.?slop|improve.?readability)\b.{0,50}(\b(code|functions?|methods?|modules?|classes|class|parsers?|handlers?|implementation|data pipeline|services?|components?|router|middleware)\b|\.(php|py|rs|[cm]?[jt]sx?|c|h|cpp|hpp)\b)|\b(clean.?up|polish).{0,40}\bcode\b|\bremove.{0,40}\bdead.?code\b|\bimprove +((the|this) +)?code +readability\b'
SKILL_TIERS[ia-simplifying-code]=1

SKILL_PATTERNS[ia-brainstorming]='brainstorm|help.?me.?think|what.?should.?we.?build|explore.{0,40}(approach|idea|option|feature)|compare.{0,30}approach|clarify.{0,30}(requirement|ambigu)|vague.{0,30}(idea|feature|requirement)'
SKILL_TIERS[ia-brainstorming]=1

SKILL_PATTERNS[ia-verification-before-completion]='verif\w*\s.{0,20}(complet|pass|success)|completion.?claim|fresh.?evidence|verify.?before.{0,15}(commit|push|pr|merge|complet)|mark.{0,15}(done|complet)|ready.?to.?merge|claim.{0,30}(fixed|done|complete)|\bverify.{0,20}\bfix.{0,30}\bdeclaring.{0,10}\bdone\b|\b(check|verify|confirm)\b.{0,35}\btests? (actually )?pass\b.{0,20}\bbefore (committ|push|merg)|\bbefore (handing off|handoff|hand-off)\b.{0,30}\b(package|cli|binary|implementation|feature|patch|fix|change|branch|build|release)\b.{0,30}\b(verify|check|confirm)\b|\b(verify|check|confirm)\b.{0,30}\b(package|cli|binary|implementation|feature|patch|fix|change|branch|build|release)\b.{0,40}\bbefore (handing off|handoff|hand-off)\b|\b(prove|confirm|check|verify)\b.{0,40}\b(bug|issue|defect|problem|regression) (is |was |really is )?fixed\b.{0,30}\bbefore (we )?(report|claim|mark|say)\b|\b(check|verify|confirm|show)\b.{0,20}\bwhat (actually )?(passed|ran|worked)\b.{0,20}\bbefore (handoff|hand-off|handing off)\b'
SKILL_TIERS[ia-verification-before-completion]=1

SKILL_PATTERNS[ia-receiving-code-review]='\breviewers?\b.{0,20}\b(said|says?|suggest[a-z]*|comment(s|ed|ing)?|flag[a-z]*|asked|requests?|requested)\b|pr.?comment|mr.?comment|address.{0,30}(review|feedback)|implement.{0,40}(suggestion|feedback)|push.?back.{0,40}review|respond.{0,40}(review|feedback)|\b(check|evaluate|assess).{0,30}\bcode review feedback\b'
SKILL_TIERS[ia-receiving-code-review]=1

# Two halves: authoring, then auditing existing tests. The audit half is anchored on
# audit/review verbs or on the regression-sensitivity question ("would still pass", "stay
# green", "actually catch") and allows only determiners and test-kind modifiers before the
# noun, so load tests, a/b tests, spec documents, and "whether the tests pass" stay out.
SKILL_PATTERNS[ia-writing-tests]='writ.{0,25}(test|spec)|add.?test|test.?quality|test.?anti.?pattern|mock.{0,40}(bad|wrong|instead)|test.?discipline|\badd.{0,20}\bregression tests?\b|\bimprove.{0,20}\bassertion quality\b|\badd( (a|an|some|more|new|missing|few|basic|unit|integration|e2e|end-to-end|regression|property|snapshot|smoke|failing|edge-case))+ tests?([ ,]+(for|to|that|covering|around|on)\b|[ .!?]*$)|\b(audit|assess|evaluate)\w* (of )?(the |our |these |those |this |all |my |its |their |any )?((\w+ )?(module|package|service|component|controller|class|parser|handler) )?((new|existing|generated|added|unit|integration|e2e|end-to-end|feature|functional|api|regression|phpunit|pytest|jest|vitest|pest|[a-z0-9_]+[^a-z0-9_ ]s) ){0,2}(tests?|test suites?|test specs?|(phpunit|pytest|jest|vitest|pest) suites?)\b|\btest.?audit|\btests?\b.{0,40}\b(false confidence|actually (test|catch|detect|verify)|(would|still|always) (still )?pass|stay green)|(weak|circular|tautolog\w*|vacuous) assertions?|\bmocked.?away\b|\bmutation (test|probe|check)|\breview\w* (the |these |those |our |all |any )?((new|added|generated|changed|updated|existing|unit|integration|e2e) )?(tests|test suites?|test files?)\b|\breview\w* (the |these |this |our )?(new|added|generated|changed|updated) test\b|\b(mutmut|stryker|cargo.?mutants|infection/infection)\b|\b(run|use|using|with|via|try|add|set.?up|configure)\w* (php )?infection\b|\binfection (run|report|score|msi|config)|\b(duplicate|duplicated|redundant|overlapping) tests\b|\btests? (are|is|look|seem)\w* (\w+ )?(redundant|duplicated?)\b|\btests? (is|are|was|were|looks?|seems?) (\w+ )?tautolog\w*|\btautological (tests?|checks?|oracles?)\b|\b(would|will|do|does|did|could) (the |these |our |any )?(existing |current |new |generated )?tests? (\w+ ){0,2}(catch|detect|notice|flag) (it|this|that|regressions?|bugs?|breakage|the (bug|regression|breakage|change)|a (bug|regression|breakage|change))\b|\bmock\w* (out |away )?(the )?(thing|code|function|class|method|subject|module|unit|service) (under test|being tested|(that )?(they|it|we)[^a-z ]?\w* (are |is )?(testing|supposed to test))|\bmocked (subject|sut|unit under test)\b|\b(tests|test files|test suites?|test cases)\b.{0,30}\b(missing from|not in|excluded from|skipped in|never run\w* in|not run\w* (in|by)|not enforced (in|by)) (the )?(ci|gate|pipeline|build)\b|\bskipped tests\b.{0,30}\bci\b|\btests (that |which )?(ci|the pipeline|the gate) never runs?\b|\btests? (are |is )?not enforced\b|\bassertions? (are|is|look|seem)\w* (\w+ )?(weak|vacuous|circular|tautolog\w*|meaningless|trivial)\b|\b(audit|assess|evaluate|review)\w* (whether|if) .{0,40}\b(tests?|test suite|suite)\b.{0,30}\b(catch|detect|flag)[a-z]* (regressions?|bugs?|failures?)\b|\b(audit|assess|evaluate|review)\w* (the )?quality of ((the|these|those|our|new|newly|generated|added|existing|unit|integration|automated) +){0,6}(tests?|test suites?)\b'
SKILL_TIERS[ia-writing-tests]=1

# --- Tier 2: Domain/Language (language/framework-specific) ---

# Generic PHP tests, jobs, and factories also occur in native extensions and
# standalone libraries. Require framework names, controller/middleware context,
# or controller-test paths; keep .php bounded so .phpt remains outside this skill.
SKILL_PATTERNS[ia-php-laravel]='\blaravel\b|\beloquent\b|\bblade\b|\bartisan\b|\bphp\b.{0,20}\bcontrollers?\b.{0,40}\b(middleware|routes?|requests?)\b|\bphp\b.{0,20}\b(middleware|routes?)\b.{0,40}\bcontrollers?\b|\btest(s|ing)?\b.{0,80}(app/http/controllers/[a-z0-9_/]+\.php\b|tests/feature/[a-z0-9_/]*controller[a-z0-9_]*\.php\b)|\bformrequest\b.{0,20}\b(authorization|validation|rule)\b|\b(authorization|authorize|validation)\b.{0,25}\bformrequest\b|\bformrequest\b.{0,20}\bauthorize\b|\bapp/policies/[a-z0-9_/]*policy\.php\b'
SKILL_TIERS[ia-php-laravel]=2

# React-intent required near .tsx/.jsx: bare `\bjsx\b|\btsx\b` fires on any .tsx path
# mention, e.g. reviews of `Avatar.tsx` (paths also contain "components", so a noun
# anchor doesn't help). `\b[jt]sx\b` needs a runtime SYMPTOM (rendering/broken/error/
# crash), which path noise lacks; `react.*test` / `hook.*component` spans are bounded.
SKILL_PATTERNS[ia-react-frontend]='react.{0,15}(component|hook|state|context|render|jsx|tsx|router|prop)|next\.?js|react.{0,20}test|\b[jt]sx\b.{0,20}(rendering|re-?render|broken|error|crash|blank|not.?updat|infinite.?loop|undefined)|\bhook[s]?\b.{0,20}component|vitest|component.?test|hook.?test|\brtl\b|testing.?library|snapshot.?test|tailwind|@theme.{0,40}token|@utility.{0,40}css|class.?variance|\bcva\b|utility.?class|dark.?mode.{0,40}css|\b(react|frontend)\b.{0,40}\b(locales?|translations?)\b|\b(locales?|translations?)\b.{0,40}\b(react|frontend)\b'
SKILL_TIERS[ia-react-frontend]=2

SKILL_PATTERNS[ia-nodejs-backend]='\bexpress\b.{0,40}(server|endpoint|route|api)|\bfastify\b|node\.?js.{0,40}(backend|server|api)|server.?side.?typescript|\bnestjs?\b|\bhono\b|\bkoa\b|\btrpc\b|\bbun\b.{0,20}(server|http|api)|\bmiddleware\b.{0,40}\b(express|node(\.?js)?)\b|\b(express|node(\.?js)?)\b.{0,40}\bmiddleware\b'
SKILL_TIERS[ia-nodejs-backend]=2

SKILL_PATTERNS[ia-python-services]='\bfastapi\b|\bpython3?\b.{0,40}\b(cli|service|services|backend|api)\b|async.{0,40}python|\bruff\b|\basyncio\b|\bty\b.{0,20}\bpyproject\.toml\b|\b(implement|build|write|configure|test)\b.{0,20}\bclick\b.{0,20}\b(command|cli|option|subcommand)\b|\buv +(add|sync|lock|run)\b|\buv\b.{0,25}\b(dependencies|dependency|pyproject\.toml)\b|\b(dependencies|dependency)\b.{0,30}\bpyproject\.toml\b|\bpyproject\.toml\b.{0,30}\b(dependencies|dependency)\b'
SKILL_TIERS[ia-python-services]=2

SKILL_PATTERNS[ia-rust-systems]='(write|review|refactor|debug|fix|implement|design|structure|optimi[sz]e|port|migrate|test)\b[^.]{0,40}\brust\b|\brust\b.{0,30}(cli|service|binary|workspace|backend|api|server|handler|async|tokio|axum)|async\s+rust|\bcargo\b.{0,20}(build|test|clippy|nextest|workspace|toml|deny)|\bclippy\b|\btokio\b|\baxum\b|\bclap\b.{0,40}(derive|parser|subcommand)|\bthiserror\b|\banyhow\b|cargo\.toml|\brustfmt\b|cargo-nextest|rust-toolchain|joinset|\bserde\b.{0,40}rust|\bcrates?\.io\b|\bcrate\b.{0,25}\bworkspace\b|\bworkspace\b.{0,25}\bcrates?\b'
SKILL_TIERS[ia-rust-systems]=2

# C vs C++ disambiguation has no lookahead available (the hook matches with `grep -qE`
# on a lowercased prompt), and `\bc\b` matches the `c` in `c++` because `+` is a
# non-word char. So every bare-`c` alternative below carries BOTH guards: a leading
# class excluding `-` (kills `objective-c code`) and a required following element that
# `+`/`#` cannot satisfy (kills `c++ code` and `c# code`). Do not simplify either guard
# to a plain `\bc\b`; all three negatives return immediately.
#
# The hooks and regression gate use C-locale grep -E. Separators here are literal
# spaces. The matcher adds a flattened copy of multiline prompts.
#
# The leading-class guard only protects the bare-`c` branches. Language-neutral
# alternatives (`\.h\b`, `segfault`, `gdb`, `valgrind`) would still fire on
# `c# segfault` or `MyClass.h in Objective-C`, so SKILL_NEGATIVE below excludes
# those two languages by name. C++ is deliberately absent from that list: a C++
# prompt naming a segfault or a header genuinely wants the C memory rules too, so
# co-firing with ia-cpp-systems is correct.
SKILL_PATTERNS[ia-c-systems]='(^|[^-a-zA-Z0-9_+#])c +(code|function|file|header|module|struct|api|library|extension|program|source|compiler|standard|string|pointer|macro|project|codebase|parser|daemon|driver|allocator|protocol|binary|server|client|buffer|callback|wrapper|routine)\b|(code|written|write|writing|program|library|implement|implemented) +in +c([^+#a-zA-Z0-9_]|$)|\bc(89|99|11|17|23) +(atomics?|standard|mode|dialect|compiler|threads?|static_assert)\b|-std=(gnu|c)(89|99|11|17|23)\b|\bstd(andard)? +c(89|99|11|17|23)\b|\.c\b|\.h\b|\bmalloc\b|\bcalloc\b|\brealloc\b|\bmemcpy\b|\bmemmove\b|\bmemset\b|\bstrncpy\b|\bstrlcpy\b|\bsnprintf\b|\bsize_t\b|(u?int(8|16|32|64)_t)|valgrind|address ?sanitizer|\basan\b|\bubsan\b|\bsegfault\b|segmentation fault|\bgdb\b|double ?free|use.?after.?free|dangling pointer|null pointer deref|pointer arithmetic|\-wall\b|\-wextra\b|\-werror\b|\-fsanitize|zend_|\bphpize\b|arginfo|gen_stub|\.phpt\b|config\.m4|php[ _-]?extension +(in|written in) +c([^+#a-zA-Z0-9_]|$)|\bzend\b.{0,20}\b(object|handler|extension)\b'
SKILL_TIERS[ia-c-systems]=2
SKILL_NEGATIVE[ia-c-systems]='\bc#|\bc sharp\b|\bcsharp\b|objective-?c\b|\bdotnet\b|\.cs\b'

SKILL_PATTERNS[ia-cpp-systems]='c\+\+|\bcpp\b|\bcxx\b|\.cpp\b|\.hpp\b|\.cc\b|\.cxx\b|\.hh\b|std::|unique_ptr|shared_ptr|weak_ptr|make_unique|make_shared|\bconstexpr\b|\bnoexcept\b|\bnullptr\b|template *<|\braii\b|move semantics|move constructor|copy constructor|rvalue|rule of (zero|five|three)|virtual (destructor|function)|\b(defaulted|deleted|noexcept|trivial|base[- ]class) +destructor\b|\bdestructor\b[^.]{0,25}\bvirtual\b|~[a-z_]+ *\(|\bvtable\b|explicit constructor|constructor[^.]{0,25}\bexplicit\b|extern +"?c"? |\bgtest\b|google ?test|\bcatch2\b|clang-tidy|clang-format|\bcmake\b|cmakelists|\bpimpl\b|\bstl\b|string_view|boost::|boost/|\bboost\.(asio|beast|filesystem|program_options|thread|system)\b'
SKILL_TIERS[ia-cpp-systems]=2

# Require a nearby database operation for generic PostgreSQL and JSONB mentions.
# Upsert wording alone also occurs in other databases and non-database stores.
SKILL_PATTERNS[ia-postgresql]='postgres(ql)?.{0,30}(quer|index|schema|table|column|migrat|partition|tune|optimi|connect|pool|vacuum|explain|perf|slow|lock|tenant|rls|jsonb|constraint|dump|replica|upsert)|(quer|schema|migrat|optimi|index|tune|slow|partition|vacuum|explain|connect|pool|deadlock|upsert).{0,30}postgres(ql)?|\bpgbouncer\b|jsonb.{0,25}(column|field|index|quer|operator|path|gin|migrat|store|nest|set|->|@>)|row.?level.?security|\brls\b.{0,20}(policy|tenant|postgres|table)|\bcte[s]?\b.{0,30}(query|recurs|select|report)|window.?function|explain.?analyze|partition.{0,40}(range|list|hash|\bby\b)|tsvector|pg_stat_|pg_class|\bpostgres(ql)?\b.{0,30}\b(failover|standby promotion)\b|\b(failover|standby promotion)\b.{0,30}\bpostgres(ql)?\b|\bwal_(writer_delay|level|keep_size)\b'
SKILL_TIERS[ia-postgresql]=2

SKILL_PATTERNS[ia-terraform]='terraform|opentofu|\biac\b|infrastructure.?as.?code|\bhcl\b|tfvars|tftest|\b(review|edit|check|inspect|update|validate|modify|audit|fix)\b.{0,80}\b[a-z0-9_-]+\.tf\b'
SKILL_TIERS[ia-terraform]=2

SKILL_PATTERNS[ia-linux-bash-scripting]='bash.?script|shell.?script|linux.?automation|system.?script|cron.?job|deployment.?script|\bshellcheck\b|\b(review|fix|harden|write|create|implement)\b.{0,35}\b(bash|shell)\b.{0,40}\b(helpers?|clis?|parsers?|scripts?|functions?)\b'
SKILL_TIERS[ia-linux-bash-scripting]=2

SKILL_PATTERNS[ia-pinescript]='pine.?script|pinescript|tradingview.{0,30}\b(pine|indicators?|strateg(y|ies)|charts?|scripts?)\b|\bindicator\b.{0,20}(pine|trading.?view)|\bstrategy\b.{0,20}(pine|trading.?view)|\.pine\b|\btradingview\b.{0,20}\brepainting\b'
SKILL_TIERS[ia-pinescript]=2

# Word-bounded UI + spaced build verb: `ui.*(build|create)` matches "b-UI-lt-in",
# "fast-UU-ID", "b-UI-lder" and any later build/create in backend review prompts.
# `\bui\b` word-bounds the token; `(design|build)\s` requires a space so CamelCase
# file names like `BuildDashboardProviders.ts` do not fire; the `frontend.*` and
# `ai.?generated.*` spans are bounded.
SKILL_PATTERNS[ia-frontend-design]='frontend.{0,25}(design|redesign|aesthetic|interface|styling)|\bui\b.{0,25}(design|redesign|build|layout|mockup|screen)|(design|redesign|build|create)\s.{0,20}(web.?component|web.?page|landing.?page|pricing.?page|dashboard|hero.?section)|design.{0,20}too.?generic|ai.?generated.{0,20}(design|look|ui)|\b(design|choose|pick|refine|adjust|create)\b.{0,25}\bcolor palette\b|visual.?identity|\bredesign.{0,30}\bpage layout\b|\b(implement|recreate|match|replicate)\b.{0,40}\b(web.?page|page|ui|interface|design) screenshot\b|\b(refine|adjust|improve)\b.{0,30}\b(typography|spacing|type scale|visual hierarchy)\b.{0,35}\b(page|interface|screen|layout|dashboard|website|checkout)\b|\b(implement|recreate|match|replicate)\b.{0,40}\bscreenshot\b.{0,20}\b(faithfully|fidelity|pixel|spacing|typography|layout)\b'
SKILL_TIERS[ia-frontend-design]=2


SKILL_PATTERNS[ia-agent-native-architecture]='autonomous.?agent|mcp.?(tool|server)|self.?modif|agent.?(native|loop|hook)|prompt.?native|pretooluse|posttooluse|\bdesign.{0,20}\bsystem prompt.{0,30}\bfile-editing agent\b|\b(design|build|define|review|architect)\b.{0,40}\b(system prompts?|shared workspace|human approvals?|approval (boundaries|flows?|workflow))\b.{0,65}\b(agents?|assistants?)\b|\b(define|design|build|adapt)\b.{0,100}\bcli\b.{0,25}\b(used by|for|consumed by) agents?\b'
SKILL_TIERS[ia-agent-native-architecture]=2

# --- Tier 3: Supporting/Workflow ---

SKILL_PATTERNS[ia-writing]='\b(write|draft|create|generate|prepare|compose|rewrite|edit|update|improve|polish|shorten|fix)\b( +(the|a|an|this|that|these|those|my|our|your|its|short|shorter|brief|concise|clear|clearer|better|new|clean|cleaner|good|draft|final|full|complete|detailed|updated|existing|current|initial|simple|plain|readable|tighter|crisp|quick|markdown)){0,3} +(pr|pull[- ]?request|mr|merge[- ]?request) +(descriptions?|bod(y|ies)|text|summar(y|ies))([.,!?;:)(]|$| +(for|to|about|with|without|that|which|so|in|from|based|using|on|of|before|after|and|or|as|by|explaining|describing|summarizing|covering|detailing|highlighting|outlining|noting|mentioning|listing|focusing|keeping|removing|making|please)\b)|\b(write|draft|create|generate|prepare|compose|rewrite|edit|update|improve|polish|shorten|fix|add)\b(( +(the|a|an|this|that|these|those|my|our|your|its|short|shorter|brief|concise|clear|clearer|better|new|clean|cleaner|good|draft|final|full|complete|detailed|updated|existing|current|initial|simple|plain|readable|tighter|crisp|quick|markdown)){0,3}( +[a-z0-9-]+)? +(entry|section|line|note|bullet|paragraph) +(to|in|for|of))?( +(the|a|an|this|that|these|those|my|our|your|its|short|shorter|brief|concise|clear|clearer|better|new|clean|cleaner|good|draft|final|full|complete|detailed|updated|existing|current|initial|simple|plain|readable|tighter|crisp|quick|markdown|project|repo|repository|root|top-level|plugin|package)){0,3} +`?(changelog|change log|readme)(\.md)?`?( +(entry|entries|section))?([,!?;:)(]|\.([[:space:]]|$)|$| +(for|to|about|with|without|that|which|so|in|from|based|using|on|of|before|after|and|or|as|by|explaining|describing|summarizing|covering|detailing|highlighting|outlining|noting|mentioning|listing|focusing|keeping|removing|making|please)\b)|\b(write|draft|create|generate|prepare|compose|rewrite|edit|update|improve|polish|shorten|fix|tighten)\b( +(the|a|an|this|that|these|those|my|our|your|its|short|shorter|brief|concise|clear|clearer|better|new|clean|cleaner|good|draft|final|full|complete|detailed|updated|existing|current|initial|simple|plain|readable|tighter|crisp|quick|markdown|mcp)){0,3} +(((system|agent|subagent|llm|developer|judge|reviewer) +prompts?|(tool|function) +descriptions?|(skill|agent|subagent) +(instructions|descriptions?)|`?skill\.md`?)([,!?;:)(]|\.([[:space:]]|$)|$| +(for|to|about|with|without|that|which|so|in|from|based|using|on|of|before|after|and|or|as|by|explaining|describing|summarizing|covering|detailing|highlighting|outlining|noting|mentioning|listing|focusing|keeping|removing|making|please)\b)|instructions +for +(the|a|an|this) +(new +)?(skill|agent|subagent|model)\b)|\b(write|draft|compose)\b +(a|an|the|this)( +(short|brief|new|review|reviewer|research|judge|worker|planner)){0,2} +prompt +(for|that|telling|instructing)\b|\b(rewrite|edit)\b +(a|an|the|this|that|these|those|my|our|your)( +(short|brief|new|long|existing|current|review|reviewer|research|judge|worker|planner)){0,2} +prompts?([,!?;:)(]|\.([[:space:]]|$)|$| +(for|to|about|with|without|that|which|so|in|from|based|using|on|of|before|after|and|or|as|by|explaining|describing|summarizing|covering|detailing|highlighting|outlining|noting|mentioning|listing|focusing|keeping|removing|making|please)\b)'
SKILL_TIERS[ia-writing]=3

SKILL_PATTERNS[ia-meta-prompting]='argue.?against|what.?could.?break|meta.?prompt|(^| )/(think|verify(-think)?|adversarial|premortem|confidence|edge|assumptions|blindspot|tensions|flip)( |$|[.!?,:]( |$))|stress.?test|\bsteelman\b|devil.?s.?advocate|\bstrongest counterargument\b|\b(analy[sz]e|examine).{0,20}\bassumptions.{0,25}\b(overturn|invalidate|undermine).{0,20}\bconclusion\b|\b(run|do|write|conduct)\b.{0,16}\bpre[- ]?mortem\b|\b(challenge|falsify|question)\b.{0,28}\b(evidence|assumptions)\b.{0,30}\b(conclusion|decision|recommendation)\b'
SKILL_TIERS[ia-meta-prompting]=3
SKILL_NEGATIVE[ia-meta-prompting]='meta.?prompt(ing)?[ ,-]+(rule|justification|test|note|budget)|meta.?prompt +every|(justif[a-z]*|budget|test)[^.]{0,30}meta.?prompt(ing)?'

SKILL_PATTERNS[ia-reflect]='(^| )/reflect( |$|[.!?,:]( |$))|session.?review|retrospective|lessons.?learned|what.?went.?wrong.{0,30}\b(last|previous|completed|finished)\b.{0,20}\b(deployment|session|sprint|release|migration)\b|\breflect on.{0,20}\bsession\b|\b(audit|review)\b.{0,55}\b(session|sprint)\b.{0,35}\b(effectiveness|mistakes|lessons|improvements|went (well|wrong))\b|\b(audit|review)\b.{0,40}\b(went (well|wrong)|lessons|mistakes)\b.{0,35}\b(session|sprint)\b|\bwhat lessons\b.{0,50}\b(debugging|incident|session|sprint|migration|release)\b.{0,30}\b(keep(ing)?|capture|retain|record)\b|\b(audit|review|assess)\b.{0,30}\bhow effective\b.{0,25}\b(session|sprint|incident)\b'
SKILL_TIERS[ia-reflect]=3


SKILL_PATTERNS[ia-document-review]='\b(refine|polish|review|audit)( +[a-z0-9-]+){0,4} +(brainstorms?|plans?|documents?|documentation|adrs?|spec(ification)?s?)\b|\bcheck.{0,20}\b(adrs?|documents?|documentation|spec(ification)?s?|plans?)\b.{0,20}\b(clarity|completeness)\b'
SKILL_TIERS[ia-document-review]=3


# Dispatch-intent only: bare `fan.?out` and bare `\bsub.?agents?\b` match a reviewed
# system's own vocabulary ("Phase 1 specialist fan-out", "the driver dispatches ONE
# post-planner subagent", `bmpm_prefix_fanout_budget`) in executor briefs. Both
# require an agent-shaped object, and the subagent form requires imperative dispatch
# framing.
SKILL_PATTERNS[ia-orchestrating-swarms]='multi.?agent|swarm|parallel [a-z ]{0,20}(agents?|reviewers?|workers?)\b|(several|multiple|three|four|five) (agents?|subagents?|reviewers?|workers?)\b|divide.?and.?conquer|\bin (a|another|its own|one) sub.?agent\b|spawn.{0,24}agents?|fan.?out\b[^.]{0,40}\b(agents?|workers?|reviewers?)\b|orchestrat[a-z]*.{0,24}agents?|agents?.{0,16}in parallel|(^|[.;:] *|\band |\bthen )(dispatch|launch|delegate to|hand off to) (a|an|one|two|three|four|five|multiple|several) ?[a-z-]{0,14} ?sub.?agents?\b|(^|[.;:] *|\band |\bthen )(please )?coordinate\b.{0,20}\b(team of )?agents\b|(^|[.;:] *|\band |\bthen )(please )?run.{0,20}\breviewers concurrently\b|(^|[.;:] *|\band |\bthen )(please )?(build|create).{0,20}\bpipeline.{0,30}\bagent output.{0,20}\b(feeds|passes)\b|\b(parallel|concurrent) +((specialist|independent|multi-lens) +){0,2}reviews?\b.{0,35}\b(synthesi[sz][a-z]*|merge|consolidat[a-z]*)\b|\b(design|build|plan|define)\b.{0,30}\b(pipeline|workflow)\b.{0,30}\bdelegat[a-z]*\b.{0,40}\b(agents?|workers?)\b'
SKILL_TIERS[ia-orchestrating-swarms]=3

# Management-intent only: bare `worktree` matches location mentions ("the worktree
# at /path/to/checkout"). A management verb near the noun is required.
SKILL_PATTERNS[ia-git-worktree]='\b(create|add|new|set.?up|make|remove|clean|prune|switch|list)\b([ /]+[a-z0-9-]+){0,4}[ /]+worktrees?|worktrees?.{0,25}(add|create|remove|prune|cleanup|list|switch)\b|parallel.?development'
SKILL_TIERS[ia-git-worktree]=3


# --- Maintenance-context suppression ---
# Skills listed here fire on any prompt mentioning their name (e.g., "the brainstorming
# skill" or "skills/ia-writing-tests/SKILL.md"), which causes high false-positive rates
# during plugin-maintenance tasks (/sync-from-repos, /audit-plugin, distiller runs).
# These skills are suppressed when the prompt is recognized as plugin-maintenance context,
# where skill names appear as references rather than user requests.
declare -A SKILL_MAINT_SUPPRESS
SKILL_MAINT_SUPPRESS[ia-brainstorming]=1
SKILL_MAINT_SUPPRESS[ia-writing-tests]=1
SKILL_MAINT_SUPPRESS[ia-planning]=1
SKILL_MAINT_SUPPRESS[ia-verification-before-completion]=1  # "verification" appears in /audit-plugin, /release pre-commit gates
SKILL_MAINT_SUPPRESS[ia-postgresql]=1                       # "postgresql" mentioned in distiller/audit prompts
SKILL_MAINT_SUPPRESS[ia-react-frontend]=1                   # skill name appears in plugin-doc/audit prompts
SKILL_MAINT_SUPPRESS[ia-writing]=1                          # fires on plugin-doc work
SKILL_MAINT_SUPPRESS[ia-terraform]=1                        # plugin doesn't use terraform; misfire on audit/sync prompts
SKILL_MAINT_SUPPRESS[ia-python-services]=1                  # fires on distiller.py work in plugin maintenance
SKILL_MAINT_SUPPRESS[ia-debugging]=1                        # plugin-maintenance tasks (auditing, skill restructuring, repo scanning) misfire as debugging

# Total skills: 27
