# Seed noise makes neural model search a selection problem and tabular benchmarks overconfident

Paweł Kuraśᵃ,*, Daniel Kleczyńskiᵇ, Kamil Warpechowskiᵃ

ᵃ Institute of Informatics, Kozminski University, Jagiellońska  
57/59, Warsaw, 03-301, Poland  
ᵇ Rzeszów University of Technology, Rzeszów, Poland  

## Abstract

Neural architecture search and hyperparameter optimization train each candidate network once and ship the best-scoring one, and tabular benchmarks score a search against the very runs it sampled. A convergence theorem for iterate–test loops instead requires retained candidates to be tested repeatedly. We measure what is lost by not doing so. We trained every configuration of three neural-network search spaces 24 times (73,728 training runs) and re-analysed the HPOBench tabular MLP benchmark (30,000 configurations on eight datasets), scoring fourteen search strategies, including SMAC and Gaussian-process Bayesian optimization, on runs they never see. Near the optimum, configurations differ by less than one seed standard deviation, so once a few hundred runs have been spent most of the regret of standard optimizers is selection rather than discovery. Single-evaluation search ships lucky runs and overstates their accuracy by 0.3–2.9 percentage points. Re-training the finalists, shipping by a lower confidence bound or an evidence gate that re-tests the two leaders brings regularized evolution and TPE to an identification floor at no extra cost. Re-training the five finalists lets regularized evolution match its 1,000-run result with about 240 runs, raises its chance of shipping one of the ten best networks at 300 runs from 75% to 97%, and cuts the share of searches overstating accuracy by more than 0.5 points from 33% to 2%. Scored as tabular benchmarks score them, the same searches show about half their true regret, re-testing methods appear unbiased and the best method changes on seven of eight datasets.

**Keywords:** neural architecture search, hyperparameter optimization, model selection, seed variance, tabular benchmarks, best-arm identification, winner's curse

---

\*Corresponding author.

Email addresses: pkuras@kozminski.edu.pl (Paweł Kuraś),  
kwarpechowski@kozminski.edu.pl (Kamil Warpechowski)  

## 1. Introduction

Most of what is known about hyperparameter optimization (HPO) and neural architecture search (NAS) comes from tabular benchmarks: tables of precomputed training results that let a search be simulated, and compared with other searches, without training anything [1–4]. The same searches are then used to choose networks in practice [5–9]. In both uses the comparison at the centre of the loop is noisy. Two training runs of the same configuration differ in initialization, data order and dropout masks, and the spread between them can be as large as the differences that model selection is meant to resolve [10–16]. Most searches nonetheless train each configuration once and ship the configuration with the best observed score [5, 17–19]. The exceptions come from algorithm configuration: SMAC's intensification and iterated racing re-evaluate incumbents before trusting them [20–22].

A convergence theorem for iterate–test loops [23] makes the missing ingredient explicit. In that theory a loop that keeps proposing variants of what it has built, and keeps testing every retained candidate again, almost surely settles on a local optimum of the utility its tests estimate. Single-evaluation search drops the second condition. It can still find good configurations, but it has no means of telling which of them is best, and the configuration it ships is selected on a single noisy draw.

Measuring the cost of this requires the utility of every configuration and a ground truth that the search has not seen. Tabular benchmarks supply the first, but they store one to five runs per configuration and score a search against the same runs it samples. A search that re-tests a configuration on such a benchmark re-reads the very runs that define its utility. We therefore trained every one of 1,024 multilayer-perceptron (MLP) configurations 24 times on each of three datasets, so that searches could draw from some runs and be scored on others. This separates the two ways a search falls short: failing to train the best configuration (discovery) and training it but shipping something else (selection). We then applied the same held-out protocol to the HPOBench tabular MLP benchmark [3], which stores five runs for each of 30,000 configurations on eight OpenML datasets, and used NAS-Bench-201 [2], whose truth cannot be held out, as a secondary test at a larger space size.

The paper makes four contributions.

- We release three exhaustively enumerated neural-network search spaces with 24 independently seeded training runs per configuration (73,728 runs with per-seed validation and test accuracy), together with a held-out scoring protocol for search strategies and a measured identification floor, the regret that no search with 16 runs per configuration can avoid.

- We decompose the regret of fourteen search strategies, including random search, regularized evolution, local search, TPE, SMAC and Gaussian-process Bayesian optimization, into discovery and selection losses, and show that after a few hundred runs almost all of the regret of efficient searches is selection, together with an inflation of reported accuracy by 0.3–2.9 percentage points.

- We compare three budget-neutral remedies (re-training the five finalists, shipping by a lower confidence bound, and an evidence gate that wraps any proposal mechanism), translate their effect into practical terms (training runs saved at equal quality, the chance of shipping one of the ten best networks, test accuracy and the reliability of the reported accuracy), show how the best split of a budget between new and repeated runs moves with a measurable noise-to-gap ratio, and identify when each remedy pays.

- We show that benchmark-style scoring, which tests and scores a search on the same stored runs, reports regrets and biases close to zero for every method that re-tests, roughly halves the regret of all methods on HPOBench, declares SMAC unbiased, and changes the winning method on seven of eight datasets.

Section 2 reviews related work and Section 3 states the problem. Section 4 describes the landscapes, the scoring protocols and the search strategies, Section 5 the results and Section 6 their consequences for practice and for benchmarking. Section 7 lists the limitations.

## 2. Related work

### 2.1. Variance of neural network training

The outcome of training a network depends on its random seed through initialization, data order, augmentation, dropout and hardware nondeterminism. Seed-to-seed differences have been shown to rival the gains reported between methods in reinforcement learning [14], language modelling [15], generative models [16], fine-tuning [11] and image classification [12, 13]. Bouthillier et al. [10] decomposed the variance of machine-learning benchmarks into its sources and recommended randomizing as many of them as possible when comparing methods. These studies concern the comparison of a few fixed methods; we ask what the same noise does inside a search that compares hundreds of configurations and keeps the best.

### 2.2. Search strategies and tabular benchmarks

Random search [5], TPE [24, 25], Gaussian-process Bayesian optimization [6, 26], regularized evolution [17] and local search [18] are standard baselines in HPO and NAS [4, 7–9]. Multi-fidelity methods such as Hyperband and BOHB [27–29] trade the number of configurations against training length. Their comparison rests largely on tabular benchmarks, which store the results of training every configuration of a fixed space: NAS-Bench-101 [1] and NAS-Bench-201 [2] for cell-based architectures, HPOBench [3] for HPO problems, and collections that unify them [30]. Surrogate benchmarks replace the table by a model fitted to training results [31, 32]. Tabular benchmarks store one to five seeds per configuration, and a simulated re-evaluation returns one of the stored results. Best-practice guidelines for NAS research recommend reporting several seeds and the mean of repeated evaluations [19, 33, 34], but to our knowledge the effect of scoring a search on the runs it has itself sampled has not been measured against a held-out truth.

### 2.3. Noise-aware search and selection

Deciding how many repeated evaluations each candidate deserves is the subject of ranking and selection [35–37] and of best-arm identification in multi-armed bandits [38–40]. Racing algorithms [21, 41, 42] discard candidates once they are statistically worse than the leader, and SMAC's intensification [20, 43] re-runs the incumbent before it can be replaced. Noisy Bayesian optimization models observation noise explicitly and recommends by posterior mean rather than by the best observation [26, 44, 45], and evolutionary computation re-samples candidates under noise [46, 47]. The evidence gate studied here is a two-arm racing step in this tradition; our contribution is not the rule but a measurement of how much of the shortfall of standard neural model search it, and two even simpler remedies, recover.

### 2.4. Selection bias in evaluation

Shipping the best of many noisy estimates overstates its value. Decision analysis calls this the optimizer's curse [48], model selection calls it selection bias in performance evaluation [49, 50], and HPO calls the resulting gap between validation and test performance overtuning [51]. The same effect drives the reuse of holdout sets and leaderboards [52–54] and has recently been corrected for in adaptive LLM benchmarking [55]. The pace of empirical work in machine learning makes such biases easy to miss [56, 57]. We quantify the bias for the configurations that neural model search ships and show that benchmark-style scoring hides most of it.

## 3. Problem formulation

### 3.1. Model search as an iterate–test loop

In the base theory [23] a frame fixes a finite set of features F and a utility U on prototypes p ⊆ F. A test returns y = U(p) + b + ε with E[ε] = 0 and Var ε ≤ σ², the team keeps a belief about every prototype it has built, and it ships the favourite, the prototype with the highest belief. In neural model search a prototype is a configuration of a network and its training, the frame is the search space, a test is one training run from a fresh random seed evaluated on a validation split, and the favourite is the network that would be deployed or reported. The five assumptions of the theorem become the following. (A1) The search space is finite and the data and metric are fixed. (A2) New configurations are variants of configurations already trained. (A3) Proposals keep including improvements with non-summable probability. (A4) Validation is unbiased and every retained configuration is re-trained infinitely often. (A5) No trained configuration is forgotten. Under (A1)– (A5) the favourite is almost surely eventually a fixed local optimum [23].

The guarantee is asymptotic and says nothing about regret at a finite budget. Among our strategies, only the iterate–test loop, whose rotating re-test eventually re-trains every configuration, and UCB re-testing satisfy (A4). Single-evaluation search violates it by construction, and the evidence gate satisfies it only for the two leading configurations. We therefore use the theorem as a source of hypotheses rather than as a guarantee for the gate: if (A4) is what single-evaluation search lacks, its shortfall should be concentrated in selection, should grow with the noise, and should be removable by repeated testing of the leaders.

### 3.2. Discovery and selection

Let U* = maxₚ U(p), let Tₜ be the set of configurations trained after t runs and let pˆₜ ∈ Tₜ be the configuration shipped. The regret of the shipped network, in percentage points (pp) of validation accuracy, splits into two non-negative parts,

$$U^* - U(\hat{p}_t) = \underbrace{U^* - \max_{p\in T_t} U(p)}_{\text{discovery loss}} + \underbrace{\max_{p\in T_t} U(p) - U(\hat{p}_t)}_{\text{selection loss}} \qquad (1)$$

Discovery loss is the shortfall of the best configuration the search has trained; selection loss is what it gives up by shipping something else. The overestimate is the observed mean of pˆₜ minus U(pˆₜ); the deployment regret is the same quantity as the regret for test accuracy.

### 3.3. Identification floor and noise-to-gap ratio

Telling two configurations ∆ apart takes about σ²/∆² runs of each [38, 39], so near the optimum even a search that has trained everything can ship the wrong configuration. We call the regret of a search that trained every configuration on all of its search runs and shipped the best mean the identification floor. For a partition of the runs of every configuration into search and truth runs it equals U_truth(arg max U_truth)−U_truth(arg max U_search). We summarize the difficulty of a landscape by the noise-to-gap ratio

$$\rho = \tilde{\sigma}/s \qquad (2)$$

where σ˜ is the median seed standard deviation among the top 5% of configurations and s is the standard deviation of their utilities. Because ρ can be estimated from a few repeated runs of good configurations, a search can measure it before it commits its budget.

## 4. Experimental setup

### 4.1. Enumerated landscapes

We built three landscapes by training every configuration of an MLP defined by ten binary choices (2¹⁰ = 1,024 configurations): hidden width 32 or 128; one or two hidden layers; ReLU or tanh; SGD with momentum 0.9 or Adam; base or tenfold learning rate (SGD 10⁻²/10⁻¹, Adam 10⁻³/10⁻²);

weight decay 0 or 5 × 10⁻⁴; dropout 0 or 0.3; batch size 64 or 256; min–max or z-score input scaling; and a constant or cosine learning-rate schedule. The three datasets, each with a fixed random split, were Digits (UCI optical digits via scikit-learn; 900 training, 400 validation and 497 test images; 20 epochs), Letter [58] (4,000/2,000/8,000; 10 epochs) and Fashion-MNIST [59] (3,000/2,000/8,000; 8 epochs). Each configuration was trained with 24 independent seeds, which control initialization, data order and dropout masks, in two independently seeded batches of 8 and 16 (generator seeds 1000 + i and 900000 + i for configuration i). Networks were trained in PyTorch [60] on CPU, the seeds of a configuration as a batch of independent networks. Diverged runs were scored at chance. Runs more than 5 pp below their configuration's median make up 0.8–1.7% of runs and give some configurations heavy lower tails. The means of the 8 and of the 16 seeds agree closely across configurations (Pearson r = 0.993–0.999).

The fourth to sixth landscapes are NAS-Bench-201 [2], whose 15,625 cell architectures (six edges, five operations each) were trained for 200 epochs on CIFAR-10, CIFAR-100 and ImageNet16-120. NAS-Bench-201 stores three runs for 7,785 cells, two for 1,621 and one for 6,219 (40%). We read the per-seed final accuracies directly from the opcode stream of the public benchmark file, without unpickling it, and checked the optima against the published values (91.61% validation accuracy for the “cifar10-valid” runs, 73.49% on CIFAR-100 and 46.77% on ImageNet16-120). For CIFAR-10 the searchable signal is the validation accuracy of the “cifar10-valid” runs and deployment is the test accuracy of the same runs; for CIFAR-100 and ImageNet16-120 the validation and test halves of the original test set are used.

### 4.2. Utility, tests and an independent ground truth

On the MLP landscapes the utility U(p) is the mean validation accuracy over the first eight seeds, which no search ever observes. A test of p returns one of the other 16 runs, drawn without replacement, so each re-test is a new training run until all 16 have been used; after that, runs are drawn again uniformly. Regret is therefore measured against a truth that is independent of everything the search has seen. The optimum U* and the local optima are computed from U, and the deployment utility D(p) is the mean test-split accuracy of the eight ground-truth runs. We report the identification floor (Section 3) as its mean and 95% range over 2,000 random 16/8 partitions of the 24 runs, together with its value for the fixed partition used in all experiments. Because the truth is itself an 8-run mean, U* is biased upwards and the floor includes truth-side noise; this offset is common to all strategies, so comparisons between them are unaffected.

NAS-Bench-201 has too few runs per cell to hold any out. There U is the mean over the stored runs and tests draw those same runs, without replacement first. Cells with a single run add a residual drawn from cells of similar utility (20 utility quantiles) that have at least two runs, rescaled by pk/(k − 1). A strategy that re-tests a cell often therefore recovers that cell's U exactly, which favours re-testing, and we report NAS-Bench-201 results as a secondary analysis under this caveat.

A configuration is a local optimum of radius r if no configuration within Hamming distance r has higher utility; we use r = 2 unless stated. To vary the noise, a test with noise multiplier m stretches the deviation of a run y from its configuration's run mean µ in logit space, logit y′ = logit µ + m(logit y−logit µ), which keeps accuracies in [0, 1]. A per-configuration shift then restores the configuration's mean over its runs, so that scaling changes the noise but not the utilities.

### 4.3. Benchmark-style scoring

To reproduce the protocol of tabular benchmarks, we built for each MLP dataset landscapes that store only the first k ∈ {2, 3, 8} of the 8 truth runs. On these, the utility is the mean of the k stored runs and tests draw from the same runs, first without replacement. Each strategy was run 100 times per landscape at seeds disjoint from all other experiments, and its regret and overestimate were computed against the k-run utility. The held-out comparison uses the protocol of Section 4.2 with the same seeds.

### 4.4. HPOBench tabular MLP benchmark

The HPOBench tabular benchmark for scikit-learn multilayer perceptrons [3, 61] stores, for 30,000 configurations (10 values each of L2 penalty, batch size, initial learning rate and width, and depths 1–3) on each of eight OpenML datasets (australian, blood-transfusion, car, credit-g, kc1, phoneme, segment, vehicle), the validation accuracy of five independently seeded training runs. We read the redistribution in the simple-hpo-bench package with a restricted unpickler. For each dataset we formed five folds: fold f holds out runs f and f + 1 mod 5 as the truth, and searches draw from the other three without replacement. Each search is scored twice, on the held-out truth and against the mean of the three runs it drew from, which is the utility a tabular benchmark storing those runs would report. Fast strategies were run 8 times per fold (40 per dataset); TPE and its gated and top-5 variants twice per fold; SMAC and GP-BO once per fold. The budget was 200 training runs. Local optima use one-gene neighbourhoods on these spaces.

### 4.5. Search strategies

All strategies spend the same number of training runs, use the same mutation operator where they mutate, and ship the configuration with the highest sample mean unless stated. **Random search** [5] trains a new uniformly random configuration each time. **Regularized evolution** (REA) [17] keeps a population of 20, draws a tournament of 5, mutates the winner in one gene and replaces the oldest member; a child identical to a configuration already trained is trained again. **Local search** [18] evaluates the one-gene neighbourhood of the current configuration in random order, moves to the best neighbour if it improves and restarts at random otherwise. **TPE** is Optuna's multivariate tree-structured Parzen estimator [24, 25] with 20 start-up trials; a configuration suggested twice is trained twice. **SMAC** [43] (version 2.4, hyperparameter-optimization facade: random-forest surrogate, expected improvement, intensification with up to three runs per configuration) treats each trial as a fresh training run and ships its incumbent. **GP-BO** uses a Gaussian process with a Matérn-5/2 kernel plus a white-noise term on ordinal encodings scaled to [0, 1], refits the kernel hyperparameters every ten runs, maximizes expected improvement over the best posterior mean across 2,000 random configurations and the one-gene neighbours of the five best after ten random initial runs, and ships the evaluated configuration with the highest posterior mean, the recommendation rule for noisy Bayesian optimization [26, 44].

Three strategies are built on repeated testing from the start. The **iterate–test loop** is the baseline loop of the base paper [23]. It works in rounds of five runs: a random one of the three leading configurations proposes five variants within two genes, one new configuration is built and trained, the three leaders are re-trained, and one previously trained configuration is re-trained in rotation. Ideas are pre-screened by an additive ridge-regression surrogate on one-hot genes fitted to the sample means; “loop without screening” builds a random idea of the round. **UCB re-testing** [62] re-trains the configuration maximizing ȳ + c σ̂√(log t/n) (c = 1) and injects a screened new variant of the favourite every fifth run. **REA with fixed re-tests** spends 60% of runs re-training a random one of the three leaders.

### 4.6. Budget-neutral remedies

We compare three ways of adding repeated testing to an existing search without changing its budget. **Top-5 re-training** spends the first 80% of the budget on the search and the last 20% re-training its five best configurations in turn, the common practice of re-evaluating finalists with more seeds [33, 34]. **LCB shipping** changes only the shipping rule: it ships the configuration with the highest empirical-Bayes lower confidence bound, the posterior mean minus one posterior standard deviation under a normal prior whose mean and variance are estimated from the sample means of all tested configurations. It needs no extra runs.

The **evidence gate** (Algorithm 1) wraps any proposal mechanism. Before each run it compares the two configurations with the highest sample means, a and b, with nₐ and nb runs. Let σˆ be the pooled within-configuration standard deviation of all re-trained configurations (0.01 until three degrees of freedom are available). The gate re-trains whichever of a and b has fewer runs if

$$\bar{y}_a - \bar{y}_b < z\,\hat{\sigma}\sqrt{1/n_a + 1/n_b} \qquad (3)$$

and otherwise passes the run to the proposal mechanism (a new REA child, a new random configuration or the next TPE suggestion). Re-tests are capped at 80% of the runs spent so far, so that new configurations keep arriving. The variant “min. 2 runs” also re-trains the leader whenever it rests on a single run, as SMAC's intensification does for incumbents [20]. The rule is a two-arm racing step in the spirit of intensification, iterated racing and LUCB-type best-arm identification [20, 21, 40], and its threshold reflects the σ²/∆² runs needed to separate two configurations ∆ apart [38].

**Algorithm 1:** Evidence gate around a proposal mechanism

```
Require: proposal mechanism Propose, budget B, threshold z (default 1),
         cap c (default 0.8)
 1: t <- 0, r <- 0                        ▷ runs spent, re-tests spent
 2: while t < B do
 3:   a, b <- the two trained configurations with the highest sample means
 4:   σ̂ <- pooled within-configuration s.d. of re-trained configurations
 5:   if a, b exist and ȳa − ȳb < z σ̂ √(1/na + 1/nb) and r < c·t then
 6:     q <- arg min_{p∈{a,b}} np ; r <- r + 1    ▷ re-train the less tested leader
 7:   else
 8:     q <- Propose()                     ▷ new configuration or optimizer suggestion
 9:   train q from a fresh seed, record its validation accuracy, t <- t + 1
10: return the configuration with the highest sample mean
```


### 4.6.1. Provenance of the gate's settings

The gate was specified with z = 1 and the 80% cap before any reported experiment. The choice followed a pilot on the Digits landscape under an earlier, circular protocol, with seeds 0–39, which are not used in any reported run, and an earlier implementation that activated the gate only once REA's population was full; there z = 1 gave the lower regret. Re-running the pilot with the final code reverses that ordering (z = 2: 0.24 pp, z = 1: 0.34 pp). We kept the pre-specified z = 1 and report z = 2 as a sensitivity analysis. Digits is also an evaluation landscape. The first full run of the comparison exposed an implementation error, in which the gate wrapped around random search never fired; after fixing it we re-ran all strategies on the same seeds.

An earlier version of the study scored searches on the runs they sampled, which inflated the apparent advantage of re-testing (Section 5.5). All results reported here were recomputed under the independent ground truth with fresh seeds, and no setting of the gate was changed after that. All earlier results are kept in the repository.

### 4.7. Cross-fitted truth

To check that conclusions do not depend on which 8 of the 24 MLP runs serve as the truth, we repeated the main strategies with each of the other two blocks of 8 runs as the truth (34 runs per strategy and landscape, 7 for TPE variants). We also counted the share of tests that drew a run already used for the same configuration, because a search can exhaust the 16 search runs of a configuration.

### 4.8. Protocol and statistics

Unless stated, the comparison uses 100 runs per strategy and landscape (20 for TPE, whose sampler dominates the computing time) with budgets up to 1,000 training runs; SMAC and GP-BO were run on the MLP landscapes at a budget of 300 (10 and 20 runs per landscape) because of their cost. The allocation experiment uses 60 runs per arm, landscape and noise level at a budget of 300; the bias experiment 60 runs per cell at a budget of 500; and the long-horizon experiment 20 runs per landscape up to 10,000 training runs. Each run of a strategy uses the same random seed on a landscape for all strategies. Error bars and ± values are 95% confidence intervals of the mean (1.96 standard errors). The primary comparison is each proposal mechanism with and without the gate at 1,000 runs on the three held-out MLP landscapes, tested with paired Wilcoxon signed-rank tests and a Holm correction over these nine tests. The corresponding nine NAS-Bench-201 tests are secondary. The rise of TPE's regret between 300 and 1,000 runs was not planned in advance. We report the deployment regret of arg max U itself as a floor. The allocation experiment varies the share of runs given to new configurations: for the loop from 0.5 to 5 new configurations per round of five, with the rest re-training the three leaders and no rotation, and for REA a re-test share from 0 to 80%. The bias experiment adds a constant b to every re-test of the current favourite, with b in units of the seed standard deviation among the top 5% of configurations. To express the remedies in practical terms we use four measures on the held-out MLP landscapes. Runs to target is the smallest budget at which the mean regret of a strategy (averaged over landscapes) reaches that of the same proposal mechanism with one run per configuration at a reference budget B₀, interpolated linearly between budgets; the saving is one minus its ratio to B₀, with a 95% interval from 300 bootstrap resamples of the runs within each landscape. For top-5 re-training, which reserves a share of each budget, we added budgets of 50, 150, 200, 400, 500 and 700 runs (100 runs per landscape; 150, 200 and 500 with 20 runs for TPE). The top-10 rate is the share of searches whose shipped configuration is one of the ten best of the 1,024 by held-out utility. Reliability is the share of searches whose reported accuracy (the observed mean of the shipped configuration) exceeds its held-out utility by more than 0.5 pp, or by more than 1 pp on HPOBench. All landscapes and experiments were produced on a two-core CPU machine, the MLP landscapes in about three hours and all search experiments in about four hours.

## 5. Results

### 5.1. Seed noise hides the optimum

The six landscapes differ in size, in the number of local optima (2 to 51 for one-gene neighbourhoods) and in how far their optimum stands out (Fig. 1 and Table A1). On every landscape the optimum leads the second-best configuration by 0.04 to 0.21 pp of validation accuracy. This is 26–48% of the seed-to-seed standard deviation among the top configurations, which ranges from 0.15 to 0.54 pp. Between 2 and 15 other configurations lie within

![Figure 1](figures/figure-1.png)

*Figure 1: Near the optimum, seed noise exceeds the differences between configurations. (a,b) The 40 best configurations of the Fashion-MNIST MLP landscape (a, 8 ground-truth seeds) and of NAS-Bench-201 on CIFAR-100 (b, 1–3 stored seeds; points without bars rest on one run), ranked by utility (mean validation accuracy); bars are ±1 s.d. over seeds. (c) Number of configurations, including the optimum, whose utility is within one or two seed standard deviations (median among the top 5%) of the optimum.*

one seed standard deviation of the optimum (Fig. 1c). For the optimum and its runner-up the σ²/∆² rule gives 4 to 15 runs each, so a single run cannot identify the optimum even after the search has trained it.

The 24 runs per configuration show how hard identification is. We split them at random into 16 search runs and 8 truth runs, 2,000 times. The configuration with the best mean over 16 runs was also best on the other 8 in only 26% of splits on Digits, 12% on Letter and 80% on Fashion-MNIST, although means over the two sets correlate at r = 0.993–0.999 across configurations. A search that trained every configuration 16 times and shipped the best mean would therefore lose on average 0.13, 0.14 and 0.02 pp (95% ranges 0–0.44, 0–0.39 and 0–0.14 pp). This is the identification floor, shared by every strategy. In the fixed split used below (the original 8 runs as truth) the floor is 0.22, 0.14 and 0 pp. On Digits the validation split has 400 images, so a single run moves in steps of 0.25 pp, more than the optimum's lead. The noise-to-gap ratio ρ ranges from 0.34 (Letter, where the top configurations are well separated) to 2.5 (Digits).

### 5.2. Single-evaluation search finds good networks and ships worse ones

We ran four single-evaluation strategies on every landscape, random search, REA, local search and TPE, each with the same budget of training runs and shipping the configuration with the highest observed mean (Fig. 2 and Table 1), and split their regret by Eq. (1).

![Figure 2](figures/figure-2.png)

*Figure 2: Re-training finalists or gating re-tests removes the selection excess at moderate budgets. Regret of the shipped network (validation accuracy of the optimum minus that of the shipped configuration, pp) against the number of training runs, for three proposal mechanisms: one run per configuration (dashed), the same search with its last 20% of runs re-training its five best configurations (dash-dotted; budgets 100, 300 and 1,000 only) and with the evidence gate (solid). Top: mean of the three MLP landscapes scored on held-out seeds; the dotted line is the identification floor. Bottom: mean of the three NAS-Bench-201 landscapes. Lines are means over landscapes of 100 runs each (20 for TPE); bands are 95% confidence intervals.*

On the MLP landscapes, which are scored on held-out runs, the more efficient searches had already trained the optimum or a near-equal configuration after 300 runs, when random search had seen less than a third of the space. At that budget selection accounted for 96–98% of the regret of local search, REA and TPE, and 46% of that of random search. By 1,000 runs, which nearly exhausts these 1,024-configuration spaces, discovery is complete by construction and the whole regret is selection (Fig. 3a). The regret above the fixed-split floor is then 0.23 pp for random search, 0.22 pp for local search, 0.12 pp for TPE and 0.04 pp for REA. On NAS-Bench-201, where the spaces are 15 times larger, REA has found a configuration within 0.015 pp of the optimum by 1,000 runs and ships one 0.26 pp below it.

More compute does not cure the problem and can make it worse. In an analysis we did not plan in advance, the regret of TPE on the MLP landscapes

![Figure 3](figures/figure-3.png)

*Figure 3: Selection dominates the regret of single-evaluation search and inflates its reported accuracy. (a) Mean regret at 1,000 training runs on the three MLP landscapes (held-out ground truth), split into discovery loss (configurations never trained) and selection loss (shipping a trained configuration worse than the best one trained); the dotted line is the identification floor. (b) Observed mean validation accuracy of the shipped network minus its utility, by landscape; hatched bars are single-evaluation strategies. On NAS-Bench-201 the utility is the mean of the same stored runs, so re-testing strategies approach zero there by construction. Error bars are 95% confidence intervals over 100 runs (20 for TPE).*

rose from 0.12 pp at 300 runs to 0.24 pp at 1,000 (paired difference 0.12±0.07 pp, Wilcoxon P = 0.0002, n = 60). The rise is concentrated on Digits (0.26 to 0.50 pp): each additional single run is another chance for a lucky draw to overtake the true leader. TPE, the best strategy at small budgets, keeps re-suggesting configurations on these finite spaces. The configuration it ships at 300 runs has 35 runs on average, against 3.7 for REA (Table A2), but this re-testing is not aimed at the comparison that decides what is shipped.

The same mechanism inflates what the search reports (Fig. 3b). On the MLP landscapes at 1,000 runs, the observed mean of the shipped network exceeds its held-out utility by 0.78 pp for random search, 0.80 pp for local search, 0.29 pp for REA and 0.39 pp for TPE. REA and TPE combined with any of the remedies below leave 0.21–0.23 pp with this truth block. Averaged over all three possible blocks of 8 truth runs, they leave 0.06–0.07 pp, against 0.26 pp for REA, 0.38 pp for TPE and 0.71 pp for random and local search. The excess is the optimizer's curse [48], and it is comparable to the gains that separate competing methods in many benchmark tables [10, 56].

### 5.3. Cheap remedies remove the selection excess

On the MLP landscapes at 1,000 runs, all three remedies of Section 4.6 bring REA and TPE to the identification floor (Fig. 2 and Table 1). Their regret above the floor falls from 0.04 and 0.12 pp to between −0.01 and 0.013 pp. For random search the remedies are weaker. Re-training its finalists leaves 0.14 pp of excess, because its 800 single runs give a poor shortlist; the gate leaves 0.03 pp; and LCB shipping cannot help, because all of its configurations have one run each. The differences among the remedies (at most 0.02 pp for REA and TPE) are smaller than the uncertainty of the 8-run truth (standard error of U* 0.06–0.09 pp), so these data do not rank them. Deployment accuracy, measured on test data from the held-out runs, improves accordingly: deployment regret falls from 0.33 to 0.17 pp for random search, from 0.20 to 0.13–0.14 pp for TPE and from 0.15 to 0.12–0.13 pp for REA. Strategies built on repeated testing from the start, the iterate–test loop, UCB re-testing and REA with a fixed 60% of re-tests, reach the same floor.

The conclusions do not depend on which runs serve as the truth. Averaged over the three blocks of 8 truth runs (Table A7), the regret at 1,000 runs falls from 0.24 to 0.09 pp for REA with the gate and to 0.08 pp with top-5 re-training, from 0.35 to 0.10 pp for TPE, and from 0.39 to 0.16 pp for random search with the gate. The block used above was the least favourable to the remedies. Once a configuration's 16 search runs are used up, further re-tests re-use them. This happened in 42–61% of the tests of the re-testing strategies and in 9% of those of REA, so part of the floor reflects the finite number of stored runs.

On the MLP landscapes at 300 runs, SMAC with intensification and GP-BO with posterior-mean recommendation reached regrets of 0.32 and 0.76 pp, behind TPE (0.12 pp) and REA with top-5 re-training (0.14 pp). GP-BO's posterior-mean recommendation gave the smallest overestimate of any strategy (0.10 pp), but at the cost of re-training a few configurations many times instead of exploring (Table A8).

The remedies differ in when they pay. Re-training the finalists at the end cost little early: at 100 runs it changed the regret on the MLP landscapes by −0.02 pp for REA, +0.01 pp for random search and +0.03 pp for TPE, and at 300 runs it gave the lowest regret of any REA variant (0.14 pp). The gate, which starts re-testing as soon as two leaders are close, raised the regret of REA at 100 runs from 0.42 to 0.74 pp and that of TPE from 0.25 to 0.38 pp, because discovery is still the larger loss early on. On NAS-Bench-201 the gate's advantage looks larger (REA 0.26 to 0.07 pp at 1,000 runs), but there re-testing re-reads the stored runs, which Section 5.5 shows inflates such advantages.

**Table 1:** Regret of the shipped network at 1,000 training runs (pp of validation accuracy). MLP landscapes are scored on held-out seeds; NAS-Bench-201 on the stored runs. The last three columns are means over the three MLP landscapes: regret, overestimate (observed minus held-out accuracy of the shipped network) and deployment regret on test data. Bold: lowest in each column. Means of 100 runs (20 for TPE); 95% confidence half-widths and other budgets are in Table A4.

| Strategy | Digits | Letter | Fashion | C-10 | C-100 | IN16 | Regret | Overest. | Deploy. |
|---|---|---|---|---|---|---|---|---|---|
| Random search | 0.55 | 0.13 | 0.37 | 0.24 | 0.94 | 0.77 | 0.352 | 0.777 | 0.334 |
| shipping by LCB | 0.55 | 0.13 | 0.37 | 0.24 | 0.94 | 0.77 | 0.352 | 0.777 | 0.334 |
| + final top-5 | 0.49 | **0.12** | 0.17 | 0.19 | 0.81 | 0.59 | 0.261 | 0.315 | 0.254 |
| + gate | 0.23 | 0.14 | 0.10 | 0.21 | 0.83 | 0.60 | 0.155 | 0.346 | 0.171 |
| Local search | 0.55 | 0.12 | 0.36 | 0.10 | 0.35 | 0.57 | 0.343 | 0.800 | 0.325 |
| REA | 0.34 | 0.14 | 0.01 | 0.09 | 0.14 | 0.54 | 0.163 | 0.289 | 0.154 |
| shipping by LCB | **0.20** | 0.14 | 0.00 | 0.07 | 0.01 | 0.49 | **0.114** | 0.217 | 0.123 |
| + final top-5 | 0.22 | 0.13 | **0.00** | 0.01 | **0.00** | 0.21 | 0.117 | 0.221 | 0.123 |
| + gate | 0.23 | 0.14 | 0.01 | 0.03 | **0.00** | 0.19 | 0.125 | 0.224 | 0.127 |
| + gate (min. 2) | 0.22 | 0.14 | 0.00 | 0.02 | 0.01 | 0.16 | 0.122 | 0.223 | 0.125 |
| + gate (z = 2) | 0.23 | 0.14 | 0.03 | 0.05 | 0.09 | 0.22 | 0.136 | 0.220 | 0.137 |
| + 60% re-tests | 0.22 | 0.14 | 0.01 | 0.03 | 0.03 | 0.17 | 0.123 | 0.227 | 0.121 |
| TPE | 0.50 | 0.14 | 0.08 | 0.04 | **0.00** | 0.36 | 0.243 | 0.391 | 0.196 |
| shipping by LCB | 0.21 | 0.14 | **0.00** | 0.01 | **0.00** | 0.19 | 0.119 | 0.212 | 0.126 |
| + final top-5 | 0.22 | 0.14 | **0.00** | 0.00 | **0.00** | **0.13** | 0.118 | 0.212 | 0.128 |
| + gate | 0.26 | 0.14 | **0.00** | **0.00** | 0.05 | 0.27 | 0.134 | 0.214 | 0.144 |
| Iterate–test loop | 0.22 | 0.14 | 0.01 | 0.15 | 0.25 | 0.19 | 0.123 | 0.225 | 0.120 |
| without screening | 0.22 | 0.14 | 0.00 | 0.07 | 0.11 | 0.23 | 0.121 | 0.224 | **0.119** |
| UCB re-testing | 0.22 | 0.14 | **0.00** | 0.06 | 0.01 | 0.19 | 0.121 | 0.223 | 0.120 |

In the primary test family of nine held-out comparisons (three mechanisms with and without the gate on the three MLP landscapes at 1,000 runs), after a Holm correction the gate is better for REA on Digits, for random search on Digits and Fashion-MNIST, and for TPE on Digits (n = 20). It is not significantly different in the other five comparisons, and on Letter it is slightly worse for REA (+0.009 pp, unadjusted P = 0.014). The secondary NAS-Bench-201 comparisons are in Table A5.

### 5.4. How much to re-train is set by the noise-to-gap ratio

To see how a budget should be split between new configurations and repeated runs, we fixed the split, from 10% to 100% of runs on new configurations (100%: every configuration trained once), for the iterate–test loop

![Figure 4](figures/figure-4.png)

*Figure 4: Evaluating every configuration once is rarely the best split of a budget. (a) Regret at 300 training runs as a function of the share of runs given to new configurations, for REA (top) and the iterate–test loop (bottom) on the three MLP landscapes (held-out truth), at the measured seed noise and with deviations stretched two- and fourfold in logit space; open circles mark the best share; error bars are 95% confidence intervals over 60 runs. (b) Best share against the noise-to-gap ratio ρ for all 36 combinations of landscape, noise level and strategy (points from the same landscape at different noise levels are not independent); colour marks whether single evaluation (100%) is the worst share.*

and for REA. We did this on all six landscapes at the measured seed noise and, as a stress test, with deviations from each configuration's mean stretched two- and fourfold (Fig. 4 and Table A3).

At the measured noise, training every configuration once was the best split in only one of 12 combinations of landscape and strategy (REA on Letter, the landscape with the best-separated optimum, where it beat the best re-testing share by 0.02 pp). The best share of new configurations was 60–80% in the other 11. Moving from single evaluation to the best share reduced the regret by a median of 0.18 pp. Within landscapes, the best share at four times the noise was lower than at the measured noise for 11 of the 12 combinations and equal for one. Across all 36 cells it fell with ρ (Fig. 4b), and with amplified noise single evaluation became the worst split in 17 of 24 cells. This matches the base theory [23]: keep building new candidates, and spend more of the tests on retained ones the noisier the tests are. Because ρ can be estimated from a few repeated runs of good configurations, a search can set its split before it starts.

### 5.5. Tabular benchmarks with few stored runs are overconfident

Tabular benchmarks score a search against the mean of the runs they store, and a re-test reads one of those same runs [1, 2]. We ran the same searches on the benchmark-style MLP landscapes of Section 4.3 and compared the regret and overestimate the benchmark reports with those measured on held-out runs (Fig. 5a,b).

The benchmark protocol makes every strategy that re-tests look nearly perfect. With 8 stored runs it reports a regret of 0.007 pp for the iterate–test loop, REA with the gate and UCB re-testing, and 0.003 pp for top-5 re-training, at 1,000 runs. The same searches lose 0.12–0.13 pp against held-out runs. The benchmark also reports their accuracy as essentially unbiased (overestimates of 0.004 pp or less), whereas the held-out overestimate is 0.22–0.23 pp. Single-evaluation search is flattered less but still flattered: the benchmark reports an overestimate of 0.15 pp for REA and 0.60 pp for random search, against 0.32 and 0.78 pp held out. In absolute terms the apparent gain from adding the gate to REA is 0.108 pp with 8 stored runs, 0.050 pp with 3 and 0.009 pp with 2, against 0.069 pp held out; ratios of regrets are misleading here because the benchmark regret of re-testing strategies is close to zero. The ranking of strategies is largely preserved across protocols. What the benchmark distorts is the level: it reports regret and bias close to zero for any method that re-reads the stored runs, a near-identity that hides the 0.12 pp of regret and 0.22 pp of bias that remain out of sample. A tabular benchmark with few runs per configuration thus confounds a method's ability to estimate utility with its ability to recover the benchmark's own estimate. Part of the held-out gap is the identification floor, which includes noise in the 8-run truth. The first version of this study fell into the same trap (Section 4.6).

### 5.6. A public benchmark reports half the regret and changes the winners

On the HPOBench tabular MLP benchmark (Section 4.4), seed noise on the small datasets is large, and at 200 training runs in a space of 30,000 configurations discovery is far from complete. Held-out regret ranged from 1.95 pp (TPE with top-5 re-training) to 2.62 pp (GP-BO), and its 95% confidence intervals across datasets (0.7–1.2 pp) overlap for all strategies (Fig. 5c and Table A6). The benchmark-style score reported roughly half of it for every strategy, between 0.98 and 1.55 pp; the gap was 0.84–1.28 pp. It also reordered the strategies. The rank correlation between the two scorings was Kendall's τ = 0.67, and the strategy with the lowest regret

![Figure 5](figures/figure-5.png)

*Figure 5: Tabular-benchmark scoring hides regret and bias and reorders methods. (a,b) The same searches on the three MLP landscapes, scored as a tabular benchmark scores them (utility and tests from the same k = 2, 3 or 8 stored runs) and on held-out runs (shaded; searches draw from 16 separate runs): regret of the shipped network at 1,000 training runs (a) and observed mean minus utility (b); hatched bars are single-evaluation strategies; means over 300 runs (100 per landscape) with 95% confidence intervals. (c) HPOBench tabular MLP benchmark at 200 runs: regret reported by benchmark-style scoring against regret on held-out runs for 14 strategies (open circles: benchmark-style; filled: held-out runs; orange: single-evaluation strategies; means over eight datasets, five folds each; Table A6).*

on a dataset changed in seven of the eight datasets. Strategies that re-test looked best under benchmark scoring: UCB re-testing, for example, ranked sixth there and eleventh on held-out runs, and SMAC second and fourth. Benchmark scoring was most misleading about reported accuracy. It put SMAC's overestimate at zero, against 0.77 pp on held-out runs, and the overestimates of single-evaluation strategies at 0.9–2.2 pp, against 1.6–2.9 pp held out.

On held-out runs, the remedies changed regret little in this discovery-limited regime. Adding the gate lowered the regret of random search by 0.22 ± 0.15 pp (P = 0.017, 320 paired runs) and left REA and TPE unchanged within ±0.3 pp; top-5 re-training changed no regret significantly. Both, however, cut the overestimate of the shipped network: the gate by 1.56, 1.74 and 0.60 pp for random search, REA and TPE, and top-5 re-training by 1.13, 0.93 and 0.41 pp (all P < 0.01).

### 5.7. Practical gains: fewer training runs, better networks, honest reports

The regrets above are fractions of a percentage point, so we translate them into quantities that matter when a network is chosen for deployment (Table 2 and Fig. 6).

The first is compute. A search with re-training of its five finalists reaches the regret that plain REA attains after 1,000 training runs with about 240 runs, 76% fewer (95% interval 68–83%). LCB shipping needs about 380 runs (62% fewer) and the evidence gate about 460 (54% fewer). The savings hold at smaller reference budgets: to match REA at 500 runs, top-5 re-training needs about 140 runs (71% fewer). For random search the gate matches the 1,000-run result with about 455 runs (54% fewer) and top-5 re-training with about 590 (41% fewer). TPE with any remedy matches its own 1,000-run regret within 100–190 runs (81–90% fewer), but this mostly reflects the rise of plain TPE's regret after 300 runs (Section 5.2): the remedies do not make TPE better than plain TPE stopped at 300 runs, they stop it from getting worse when it runs longer. Because every run is a full training of a network, these fractions are fractions of the GPU or CPU time of the search.

The second is the network that is shipped. At 300 runs, plain REA shipped one of the ten best of the 1,024 configurations in 75% of searches; with top-5 re-training it did so in 97%, with LCB shipping in 89% and with the gate in 90%. For random search the rate rose from 61% to 76% with top-5 re-training. At 1,000 runs every remedy of REA shipped a top-10 network in at least 99.7% of searches, against 93% without. On held-out test data the shipped network of REA at 300 runs lost 0.153 pp to the best deployable configuration with top-5 re-training instead of 0.218 pp, a 30% smaller shortfall, and the gate halved the shortfall of random search at 1,000 runs (0.334 to 0.171 pp).

The third is the number the search reports. With one run per configuration, 33% of REA searches and 61% of random searches at 300 runs reported an accuracy more than 0.5 pp above the held-out utility of the network they shipped. Top-5 re-training reduced these shares to 2% and 6%, and at 1,000 runs at most 0.3% of REA searches with any remedy overstated its accuracy by that much (8.7% without). On HPOBench, where seed noise is larger, plain REA overstated its accuracy by more than 1 pp in 70% of searches and random search in 65%; the gate reduced these shares to 43% and 40%, a level similar to SMAC's 38%. A remedy therefore makes the reported validation accuracy usable as an estimate, which matters when it decides whether a model meets an acceptance threshold or beats a baseline.

**Table 2:** Practical gains on the three held-out MLP landscapes. Unindented rows train each configuration once; indented rows add a remedy. Runs to target: training runs needed to reach the regret of the same proposal mechanism with one run per configuration at 1,000 runs (saving and 95% bootstrap interval in brackets). Top-10: share of searches shipping one of the ten best of 1,024 configurations. Overstated: share of searches reporting an accuracy more than 0.5 pp above the held-out utility of the shipped network. Deploy.: deployment regret on test data (pp). Means over landscapes of 100 searches each (20 for TPE). ᵃPlain TPE's regret at 1,000 runs (0.24 pp) is higher than at 300 runs (0.12 pp).

| Strategy | Runs to target (saving) | Top-10 (300 r) | Overstated (300 r) | Deploy. (300 r) | Top-10 (1,000 r) | Overstated (1,000 r) | Deploy. (1,000 r) |
|---|---|---|---|---|---|---|---|
| Random search | 1,000 | 61% | 61% | 0.535 | 71% | 70% | 0.334 |
| + final top-5 | 588 (41%, 33–57) | 76% | 6% | 0.507 | 82% | 19% | 0.254 |
| + gate | 455 (54%, 46–61) | 71% | 20% | 0.467 | 95% | 19% | 0.171 |
| REA | 1,000 | 75% | 33% | 0.218 | 93% | 9% | 0.154 |
| + final top-5 | 239 (76%, 68–83) | 97% | 2% | 0.153 | 100% | 0% | 0.123 |
| + LCB shipping | 380 (62%, 52–73) | 89% | 15% | 0.188 | 100% | 0% | 0.123 |
| + gate | 460 (54%, 31–63) | 90% | 5% | 0.202 | 100% | 0% | 0.127 |
| TPE | 1,000 | 97% | 3% | 0.140 | 80% | 23% | 0.196 |
| + final top-5 | 115 (89%, 87–90)ᵃ | 100% | 0% | 0.145 | 100% | 0% | 0.128 |
| + LCB shipping | 98 (90%, 85–91)ᵃ | 100% | 0% | 0.140 | 100% | 0% | 0.126 |
| + gate | 189 (81%, 74–87)ᵃ | 95% | 0% | 0.160 | 98% | 0% | 0.144 |

### 5.8. Bias tolerance and convergence

Two further checks are in Fig. A1. A bias added to every re-test of the current favourite, as when practitioners re-run a favoured configuration with more care, cost at most 0.15 pp on the MLP landscapes until it exceeded two seed standard deviations, and 0.4–1.5 pp at eight. As in the base theory [23], a bias does harm only once it can reverse comparisons the evidence would otherwise decide. In runs of up to 10,000 training runs, re-testing strategies converged to a local optimum of the utility their tests estimate: under the gate on NAS-Bench-201 in all 60 runs, and on the MLP landscapes to the identification floor. Single-evaluation search converged more slowly, and only because on a finite space it eventually re-trains configurations by chance.

## 6. Discussion

Attention in neural model search usually goes to whether the search is good enough. Where the truth is known and scored out of sample, the larger problem, once a few hundred training runs have been spent, is choosing among what has been found. Near the optimum a single run cannot rank

![Figure 6](figures/figure-6.png)

*Figure 6: Remedies reach the same regret with fewer training runs and ship better networks. (a,b) Regret of the shipped network on the three held-out MLP landscapes against the number of training runs for REA (a) and TPE (b) with one run per configuration and with each remedy; the dotted line is the regret with one run per configuration at 1,000 runs, which the remedies reach much earlier. Means over landscapes of 100 searches each (20 for TPE). (c) Share of searches at 300 runs whose shipped network is one of the ten best of the 1,024 configurations (LCB shipping does not apply to random search, whose configurations all have one run).*

configurations, and searches that evaluate each candidate once ship lucky runs and report inflated accuracies.

### 6.1. Consequences for practice

A search should not trust a single run of its winner. Reserving the last fifth of the budget to re-train the five best configurations, or shipping by a lower confidence bound once configurations have several runs, removed the selection excess of REA and TPE at moderate and large budgets. Both are one-line changes to an existing pipeline, and in our data they pay back several times over: REA with top-5 re-training reached its 1,000-run quality with a quarter of the training runs, shipped a top-10 network in 97% instead of 75% of searches at 300 runs, and almost never overstated the accuracy it reported. For a team that runs model searches routinely, the same compute buys either the same network two to four times sooner or a more reliably chosen network with a trustworthy accuracy estimate. The evidence gate did the same without fixing the number of finalists or a reserve in advance, but it cost discovery at small budgets, so it suits searches whose budget is large relative to the space. The best share of runs for re-testing grows with the noise-to-gap ratio, which a practitioner can estimate from a handful of repeated runs of good configurations before choosing between these remedies.

Finally, the accuracy reported for a shipped network should be the mean of fresh runs of that configuration taken after selection. Otherwise it is a biased estimate [49, 52, 55], here by 0.3–0.8 pp on the MLP landscapes and 1.6–2.9 pp on HPOBench.

### 6.2. Consequences for benchmarking

Tabular benchmarks with a few stored runs per configuration score a search against the very runs it re-reads. On our MLP data that made re-testing strategies look free of regret and of bias. On HPOBench, a benchmark widely used to compare optimizers, it halved every method's regret, declared SMAC unbiased and changed the winning method on seven of eight datasets. Benchmarks that are used to compare noise-handling, re-evaluation or multi-fidelity methods should store enough runs to hold some out and should score against those; where that is impossible, as on NAS-Bench-201, the comparison of methods that re-test with methods that do not should be reported as favouring the former by construction. Surrogate benchmarks [31, 32] inherit the problem if their noise model is fitted to, and scored against, the same few runs.

### 6.3. Relation to prior work and to the theory

None of the remedies is new on its own. Re-evaluating incumbents is standard in algorithm configuration [20–22]; allocation of replications is the subject of ranking and selection and best-arm identification [35, 36, 38, 39]; noisy evolutionary optimization re-samples candidates [46]; and NAS guidelines recommend multi-seed evaluation [33, 34]. What this study adds is a measurement in neural model search, scored against held-out runs. It shows how much of the shortfall of standard optimizers is selection, how large the irreducible part is, how the best split of a budget moves with the noise-to-gap ratio, and how much the standard benchmark protocol distorts all of these. The convergence theorem for iterate–test loops [23] served as a source of hypotheses, not as a guarantee: it is asymptotic, and it certifies the loop and UCB re-testing, which re-test every retained configuration, but not the gate, which re-tests only two.

## 7. Limitations

The search spaces are small by the standards of modern training: MLPs on small tabular and image datasets, HPOBench's scikit-learn MLPs with five stored runs, and the NAS-Bench-201 cell space, whose truth could not be held out. On the 1,024-configuration MLP spaces a budget of 1,000 runs nearly exhausts the space, so discovery is close to complete there by construction. Seeds are the only noise source we vary; data splits, hardware nondeterminism and evaluation subsampling add further noise [10, 13]. Noise multipliers above one are extrapolations. We did not compare multi-fidelity methods [27, 28], for which a held-out protocol would require learning curves from several seeds. SMAC and GP-BO were run with fewer repetitions than the cheaper strategies because of their cost. In large-scale training, budgets are counted in tens of runs, where our results favour discovery and late re-training over early re-testing. Measuring the noise-to-gap ratio in such regimes, for example across fine-tuning seeds of pretrained networks, is the most direct next step.

## 8. Conclusions

Training every configuration of three neural search spaces 24 times and re-analysing a public HPO benchmark with held-out runs shows that, near the optimum, seed noise is larger than the differences that model search is asked to resolve. After a few hundred runs, efficient searches have usually trained a near-optimal network; what they lose is the choice among the networks they have trained, and what they report is inflated by the same choice. Re-training the finalists, shipping by a lower confidence bound or gating re-tests on the evidence recovers most of that loss at no extra cost; for regularized evolution, re-training the five finalists reached the 1,000-run quality with 76% fewer training runs and made a top-10 network and an honest accuracy estimate the norm rather than the exception. Tabular benchmarks that score a search on the runs it has already seen make the problem nearly invisible. The characteristic error of model search under seed noise is not a shortage of good candidates but trust in a single favourable run of the candidate the search likes best.

## CRediT authorship contribution statement

**Paweł Kuraś:** Conceptualization, Methodology, Software, Formal analysis, Investigation, Visualization, Writing – original draft. **Daniel Kleczyński:** Methodology, Validation, Writing – review & editing. **Kamil Warpechowski:** Validation, Writing – review & editing.

## Declaration of competing interest

The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.

## Funding

This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.

## Data availability

The three enumerated MLP landscapes (73,728 training runs with per-seed validation and test accuracy), the compact NAS-Bench-201 and HPOBench tables derived for this study, the testbed (landscape builders, search strategies, evidence gate, experiment runner), the raw results and the scripts that produce every figure and table are available at https://github.com/zxhouse/iterate-test-ml under the MIT licence. The original NAS-Bench-201 and HPOBench data are available from their authors [2, 3].

## Declaration of generative AI and AI-assisted technologies in the writing process

During the preparation of this work the authors used Claude (Anthropic) to write the testbed code, run the experiments and draft the manuscript. The authors have reviewed and edited the output and take full responsibility for the content of the publication.

## References

[1] C. Ying, A. Klein, E. Christiansen, E. Real, K. Murphy, F. Hutter, NAS-Bench-101: towards reproducible neural architecture search, Proceedings of the 36th International Conference on Machine Learning 97 (2019) 7105–7114.

[2] X. Dong, Y. Yang, NAS-Bench-201: extending the scope of reproducible neural architecture search, International Conference on Learning Representations (ICLR 2020) (2020).

[3] K. Eggensperger, P. Müller, N. Mallik, M. Feurer, R. Sass, A. Klein, N. Awad, M. Lindauer, F. Hutter, HPOBench: a collection of reproducible multi-fidelity benchmark problems for HPO, Advances in Neural Information Processing Systems, Datasets and Benchmarks Track (2021).

[4] B. Bischl, M. Binder, M. Lang, T. Pielok, J. Richter, S. Coors, J. Thomas, T. Ullmann, M. Becker, A.-L. Boulesteix, D. Deng, M. Lindauer, Hyperparameter optimization: foundations, algorithms, best practices, and open challenges, WIREs Data Mining and Knowledge Discovery 13 (2) (2023) e1484.

[5] J. Bergstra, Y. Bengio, Random search for hyper-parameter optimization, Journal of Machine Learning Research 13 (2012) 281–305.

[6] J. Snoek, H. Larochelle, R. P. Adams, Practical Bayesian optimization of machine learning algorithms, Advances in Neural Information Processing Systems 25 (2012) 2951–2959.

[7] T. Elsken, J. H. Metzen, F. Hutter, Neural architecture search: a survey, Journal of Machine Learning Research 20 (55) (2019) 1–21.

[8] L. Yang, A. Shami, On hyperparameter optimization of machine learning algorithms: theory and practice, Neurocomputing 415 (2020) 295–316. doi:10.1016/j.neucom.2020.07.061.

[9] X. He, K. Zhao, X. Chu, AutoML: a survey of the state-of-the-art, Knowledge-Based Systems 212 (2021) 106622. doi:10.1016/j.knosys. 2020.106622.

[10] X. Bouthillier, P. Delaunay, M. Bronzi, A. Trofimov, B. Nichyporuk, J. Szeto, N. Mohammadi Sepahvand, E. Raff, K. Madan, V. Voleti, S. Ebrahimi Kahou, V. Michalski, T. Arbel, C. Pal, G. Varoquaux, P. Vincent, Accounting for variance in machine learning benchmarks, Proceedings of Machine Learning and Systems 3 (2021) 747–769.

[11] J. Dodge, S. Gururangan, D. Card, R. Schwartz, N. A. Smith, Show your work: improved reporting of experimental results, Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing (2019) 2185–2194.

[12] D. Picard, Torch.manual_seed(3407) is all you need: on the influence of random seeds in deep learning architectures for computer vision, Preprint at https://arxiv.org/abs/2109.08203 (2021).

[13] C. Summers, M. J. Dinneen, Nondeterminism and instability in neural network optimization, in: Proceedings of the 38th International Conference on Machine Learning, Vol. 139 of Proceedings of Machine Learning Research, 2021, pp. 9913–9922.

[14] P. Henderson, R. Islam, P. Bachman, J. Pineau, D. Precup, D. Meger, Deep reinforcement learning that matters, Proceedings of the AAAI Conference on Artificial Intelligence 32 (2018) 3207–3214.

[15] G. Melis, C. Dyer, P. Blunsom, On the state of the art of evaluation in neural language models, International Conference on Learning Representations (2018).

[16] M. Lucic, K. Kurach, M. Michalski, S. Gelly, O. Bousquet, Are GANs created equal? A large-scale study, Advances in Neural Information Processing Systems 31 (2018) 700–709.

[17] E. Real, A. Aggarwal, Y. Huang, Q. V. Le, Regularized evolution for image classifier architecture search, Proceedings of the AAAI Conference on Artificial Intelligence 33 (2019) 4780–4789.

[18] C. White, S. Nolen, Y. Savani, Exploring the loss landscape in neural architecture search, Proceedings of the 37th Conference on Uncertainty in Artificial Intelligence 161 (2021) 654–664.

[19] L. Li, A. Talwalkar, Random search and reproducibility for neural architecture search, Proceedings of the 35th Conference on Uncertainty in Artificial Intelligence 115 (2019) 367–377.

[20] F. Hutter, H. H. Hoos, K. Leyton-Brown, Sequential model-based optimization for general algorithm configuration, Learning and Intelligent Optimization (LION 5), Lecture Notes in Computer Science 6683 (2011) 507–523.

[21] M. López-Ibáñez, J. Dubois-Lacoste, L. Pérez Cáceres, M. Birattari, T. Stützle, The irace package: iterated racing for automatic algorithm configuration, Operations Research Perspectives 3 (2016) 43–58.

[22] K. Eggensperger, M. Lindauer, F. Hutter, Pitfalls and best practices in algorithm configuration, Journal of Artificial Intelligence Research 64 (2019) 861–893.

[23] P. Kuraś, A. Michalski, A. Gerka, P. Organiściak, When does design thinking work? A convergence theorem for the iterate–test core, Preprint at https://arxiv.org/abs/2611.03034, arXiv:2611.03034 (2026).

[24] J. Bergstra, R. Bardenet, Y. Bengio, B. Kégl, Algorithms for hyperparameter optimization, Advances in Neural Information Processing Systems 24 (2011) 2546–2554.

[25] T. Akiba, S. Sano, T. Yanase, T. Ohta, M. Koyama, Optuna: a next-generation hyperparameter optimization framework, Proceedings of the 25th ACM SIGKDD International Conference on Knowledge Discovery and Data Mining (2019) 2623–2631.

[26] P. I. Frazier, A tutorial on Bayesian optimization, arXiv preprint arXiv:1807.02811 (2018).

[27] L. Li, K. Jamieson, G. DeSalvo, A. Rostamizadeh, A. Talwalkar, Hyperband: a novel bandit-based approach to hyperparameter optimization, Journal of Machine Learning Research 18 (185) (2018) 1–52.

[28] S. Falkner, A. Klein, F. Hutter, BOHB: robust and efficient hyperparameter optimization at scale, Proceedings of the 35th International Conference on Machine Learning 80 (2018) 1437–1446.

[29] K. Jamieson, A. Talwalkar, Non-stochastic best arm identification and hyperparameter optimization, in: Proceedings of the 19th International Conference on Artificial Intelligence and Statistics, Vol. 51 of Proceedings of Machine Learning Research, 2016, pp. 240–248.

[30] Y. Mehta, C. White, A. Zela, A. Krishnakumar, G. Zabergja, S. Moradian, M. Safari, K. Yu, F. Hutter, NAS-Bench-Suite: NAS evaluation is (now) surprisingly easy, in: International Conference on Learning Representations, 2022.

[31] A. Zela, J. N. Siems, L. Zimmer, J. Lukasik, M. Keuper, F. Hutter, Surrogate NAS benchmarks: going beyond the limited search spaces of tabular NAS benchmarks, in: International Conference on Learning Representations, 2022.

[32] F. Pfisterer, L. Schneider, J. Moosbauer, M. Binder, B. Bischl, YAHPO Gym – an efficient multi-objective multi-fidelity benchmark for hyperparameter optimization, in: Proceedings of the First International Conference on Automated Machine Learning, Vol. 188 of Proceedings of Machine Learning Research, 2022.

[33] M. Lindauer, F. Hutter, Best practices for scientific research on neural architecture search, Journal of Machine Learning Research 21 (243) (2020) 1–18.

[34] A. Yang, P. M. Esperança, F. M. Carlucci, NAS evaluation is frustratingly hard, International Conference on Learning Representations (2020).

[35] S.-H. Kim, B. L. Nelson, Selecting the best system, in: Handbooks in Operations Research and Management Science, Vol. 13, Elsevier, 2006, pp. 501–534.

[36] C.-H. Chen, J. Lin, E. Yücesan, S. E. Chick, Simulation budget allocation for further enhancing the efficiency of ordinal optimization, Discrete Event Dynamic Systems 10 (2000) 251–270.

[37] P. I. Frazier, W. B. Powell, S. Dayanik, A knowledge-gradient policy for sequential information collection, SIAM Journal on Control and Optimization 47 (5) (2008) 2410–2439.

[38] E. Even-Dar, S. Mannor, Y. Mansour, Action elimination and stopping conditions for the multi-armed bandit and reinforcement learning problems, Journal of Machine Learning Research 7 (2006) 1079–1105.

[39] J.-Y. Audibert, S. Bubeck, R. Munos, Best arm identification in multi-armed bandits, Proceedings of the 23rd Conference on Learning Theory (2010) 41–53.

[40] S. Kalyanakrishnan, A. Tewari, P. Auer, P. Stone, PAC subset selection in stochastic multi-armed bandits, in: Proceedings of the 29th International Conference on Machine Learning, 2012, pp. 655–662.

[41] O. Maron, A. W. Moore, The racing algorithm: model selection for lazy learners, Artificial Intelligence Review 11 (1997) 193–225.

[42] M. Birattari, T. Stützle, L. Paquete, K. Varrentrapp, A racing algorithm for configuring metaheuristics, in: Proceedings of the Genetic and Evolutionary Computation Conference (GECCO 2002), 2002, pp. 11–18.

[43] M. Lindauer, K. Eggensperger, M. Feurer, A. Biedenkapp, D. Deng, C. Benjamins, T. Ruhopf, R. Sass, F. Hutter, SMAC3: a versatile Bayesian optimization package for hyperparameter optimization, Journal of Machine Learning Research 23 (54) (2022) 1–9.

[44] V. Picheny, T. Wagner, D. Ginsbourger, A benchmark of kriging-based infill criteria for noisy optimization, Structural and Multidisciplinary Optimization 48 (3) (2013) 607–626.

[45] B. Letham, B. Karrer, G. Ottoni, E. Bakshy, Constrained Bayesian optimization with noisy experiments, Bayesian Analysis 14 (2) (2019) 495– 519.

[46] Y. Jin, J. Branke, Evolutionary optimization in uncertain environments—a survey, IEEE Transactions on Evolutionary Computation 9 (3) (2005) 303–317.

[47] D. V. Arnold, H.-G. Beyer, A comparison of evolution strategies with other direct search methods in the presence of noise, Computational Optimization and Applications 24 (2003) 135–159.

[48] J. E. Smith, R. L. Winkler, The optimizer's curse: skepticism and post-decision surprise in decision analysis, Management Science 52 (3) (2006) 311–322.

[49] G. C. Cawley, N. L. C. Talbot, On over-fitting in model selection and subsequent selection bias in performance evaluation, Journal of Machine Learning Research 11 (2010) 2079–2107.

[50] S. Varma, R. Simon, Bias in error estimation when using cross-validation for model selection, BMC Bioinformatics 7 (2006) 91.

[51] L. Schneider, B. Bischl, M. Feurer, Overtuning in hyperparameter optimization, Proceedings of the Fourth International Conference on Automated Machine Learning 293 (2025).

[52] C. Dwork, V. Feldman, M. Hardt, T. Pitassi, O. Reingold, A. Roth, The reusable holdout: preserving validity in adaptive data analysis, Science 349 (6248) (2015) 636–638.

[53] A. Blum, M. Hardt, The Ladder: a reliable leaderboard for machine learning competitions, in: Proceedings of the 32nd International Conference on Machine Learning, Vol. 37 of Proceedings of Machine Learning Research, 2015, pp. 1006–1014.

[54] B. Recht, R. Roelofs, L. Schmidt, V. Shankar, Do ImageNet classifiers generalize to ImageNet?, Proceedings of the 36th International Conference on Machine Learning 97 (2019) 5389–5400.

[55] Y. Xu, J. Zhang, H. Sun, Z. Zhou, T. Cao, V. Aggarwal, Towards reliable LLM evaluation: correcting the winner's curse in adaptive benchmarking, Advances in Neural Information Processing Systems (NeurIPS 2026); preprint at https://arxiv.org/abs/2605.05973 (2026).

[56] D. Sculley, J. Snoek, A. Rahimi, A. Wiltschko, Winner's curse? On pace, progress, and empirical rigor, International Conference on Learning Representations (Workshop Track) (2018).

[57] Z. C. Lipton, J. Steinhardt, Troubling trends in machine learning scholarship, Queue 17 (1) (2019) 45–77.

[58] P. W. Frey, D. J. Slate, Letter recognition using Holland-style adaptive classifiers, Machine Learning 6 (1991) 161–182.

[59] H. Xiao, K. Rasul, R. Vollgraf, Fashion-MNIST: a novel image dataset for benchmarking machine learning algorithms, Preprint at https://arxiv.org/abs/1708.07747 (2017).

[60] A. Paszke, S. Gross, F. Massa, A. Lerer, J. Bradbury, G. Chanan, T. Killeen, Z. Lin, N. Gimelshein, L. Antiga, A. Desmaison, A. Köpf, E. Yang, Z. DeVito, M. Raison, A. Tejani, S. Chilamkurthy, B. Steiner, L. Fang, J. Bai, S. Chintala, PyTorch: an imperative style, high-performance deep learning library, Advances in Neural Information Processing Systems 32 (2019) 8024–8035.

[61] F. Pedregosa, et al., Scikit-learn: machine learning in Python, Journal of Machine Learning Research 12 (2011) 2825–2830.

[62] P. Auer, N. Cesa-Bianchi, P. Fischer, Finite-time analysis of the multi-armed bandit problem, Machine Learning 47 (2002) 235–256.

## Appendix A. Additional tables and figure

![Figure A1](figures/figure-a1.png)

*Figure A1: Bias tolerance and convergence. (a,b) Extra regret at 500 runs when every re-test of the current favourite is inflated by b, in units of the seed standard deviation σ among the top 5%, for the iterate–test loop (a) and REA with the gate (b) on the three MLP landscapes, at the measured and twice the measured noise; means of the three landscape means (60 runs each); error bars are 95% confidence intervals across landscapes; the dashed line marks b = σ; the horizontal axis is linear below 0.5 and logarithmic above. (c) Share of runs in which the shipped configuration is a local optimum (radius two) on NAS-Bench-201, determined by enumeration (20 runs per landscape and strategy).*

**Table A1:** The six enumerated landscapes. U *: optimum of mean validation accuracy; s.d. top 5%: standard deviation of utility among the top 5% of configurations; seed s.d.: median seed standard deviation among the top 5%; lead: U* minus the second-best utility; LOᵣ: number of local optima of radius r; D(arg max U): test accuracy of the validation optimum; Spearman: rank correlation of validation and test utility over all configurations.

| Landscape | Configs | Seeds | U* (%) | Mean U (%) | s.d. top 5% (pp) | Seed s.d. (pp) | Lead (pp) | ρ | LO₁ | LO₂ | Spearman |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MLP Digits | 1,024 | 8 | 97.78 | 90.98 | 0.20 | 0.50 | 0.16 | 2.50 | 14 | 2 | 0.957 |
| MLP Letter | 1,024 | 8 | 91.87 | 61.48 | 1.57 | 0.54 | 0.14 | 0.34 | 2 | 1 | 1.000 |
| MLP Fashion | 1,024 | 8 | 84.57 | 79.62 | 0.28 | 0.39 | 0.14 | 1.41 | 11 | 2 | 0.992 |
| NB201 C-10 | 15,625 | 3 | 91.61 | 83.65 | 0.35 | 0.15 | 0.04 | 0.43 | 22 | 3 | 0.995 |
| NB201 C-100 | 15,625 | 3 | 73.49 | 61.25 | 0.66 | 0.39 | 0.19 | 0.59 | 31 | 1 | 0.991 |
| NB201 IN16 | 15,625 | 3 | 46.77 | 33.77 | 0.61 | 0.46 | 0.21 | 0.75 | 51 | 3 | 0.993 |

**Table A2:** How strategies spend their runs. Mean over landscapes and runs of the number of distinct configurations trained, the number of runs of the shipped configuration, the selection loss (pp) and the overestimate of the shipped model (pp), at 300 and 1,000 training runs.

| Strategy | Distinct | Runs of shipped | Selection | Overest. | Distinct | Runs of shipped | Selection | Overest. |
|---|---|---|---|---|---|---|---|---|
| Random search | 300 | 1.0 | 0.218 | 0.462 | 1000 | 1.0 | 0.267 | 0.605 |
| + final top-5 | 240 | 12.4 | 0.071 | 0.080 | 800 | 35.5 | 0.120 | 0.167 |
| + gate | 242 | 12.1 | 0.064 | 0.218 | 875 | 22.4 | 0.086 | 0.288 |
| Local search | 300 | 1.0 | 0.289 | 0.645 | 1000 | 1.0 | 0.315 | 0.722 |
| REA | 184 | 3.7 | 0.240 | 0.453 | 399 | 15.5 | 0.204 | 0.384 |
| + final top-5 | 157 | 15.2 | 0.081 | 0.136 | 350 | 51.1 | 0.085 | 0.135 |
| + gate | 121 | 29.2 | 0.074 | 0.175 | 333 | 60.0 | 0.081 | 0.181 |
| + gate (min. 2) | 120 | 27.8 | 0.083 | 0.162 | 328 | 63.0 | 0.076 | 0.154 |
| + gate (z = 2) | 75 | 41.6 | 0.070 | 0.097 | 227 | 132.2 | 0.070 | 0.128 |
| + 60% re-tests | 100 | 27.2 | 0.072 | 0.136 | 226 | 136.1 | 0.071 | 0.124 |
| TPE | 213 | 35.1 | 0.086 | 0.129 | 648 | 108.1 | 0.176 | 0.253 |
| + final top-5 | 176 | 37.4 | 0.071 | 0.112 | 530 | 152.7 | 0.065 | 0.110 |
| + gate | 146 | 45.7 | 0.066 | 0.105 | 555 | 135.4 | 0.078 | 0.129 |
| Iterate–test loop | 64 | 29.4 | 0.066 | 0.118 | 204 | 135.7 | 0.066 | 0.120 |
| without screening | 64 | 23.4 | 0.055 | 0.105 | 204 | 113.8 | 0.069 | 0.121 |
| UCB re-testing | 64 | 87.5 | 0.057 | 0.104 | 204 | 498.2 | 0.063 | 0.114 |

**Table A3:** Regret (pp) under scaled seed noise. Each run's deviation from its configuration's run mean is stretched by the noise multiplier in logit space; mean over six landscapes, 40 runs each (MLP landscapes scored on held-out seeds). Under amplified noise the single-evaluation strategies get worse as the budget grows.

| Noise multiplier | Runs | Random search | REA | REA + gate | Iterate–test loop |
|---|---|---|---|---|---|
| ×0.5 | 100 | 1.10 | 0.38 | 0.67 | 0.96 |
| ×0.5 | 300 | 0.65 | 0.13 | 0.17 | 0.41 |
| ×0.5 | 1,000 | 0.36 | 0.10 | 0.08 | 0.19 |
| ×1 | 100 | 1.19 | 0.53 | 0.86 | 1.05 |
| ×1 | 300 | 0.74 | 0.29 | 0.23 | 0.45 |
| ×1 | 1,000 | 0.46 | 0.19 | 0.10 | 0.19 |
| ×2 | 100 | 2.04 | 1.23 | 1.19 | 1.21 |
| ×2 | 300 | 2.45 | 1.53 | 0.46 | 0.51 |
| ×2 | 1,000 | 3.07 | 1.42 | 0.30 | 0.24 |
| ×4 | 100 | 3.12 | 2.80 | 1.75 | 1.45 |
| ×4 | 300 | 3.98 | 3.17 | 0.93 | 0.70 |
| ×4 | 1,000 | 6.64 | 3.03 | 0.82 | 0.45 |

**Table A4:** Regret (pp) by budget with 95% confidence half-widths. Mean over 100 runs per landscape (20 for TPE).

| Runs | Strategy | Digits | Letter | Fashion | C-10 | C-100 | IN16 |
|---|---|---|---|---|---|---|---|
| 100 | Random search | 0.71±0.09 | 1.77±0.28 | 0.80±0.09 | 0.59±0.06 | 2.22±0.18 | 1.68±0.13 |
| 100 | + final top-5 | 0.52±0.07 | 2.08±0.30 | 0.69±0.09 | 0.66±0.07 | 2.23±0.17 | 1.63±0.14 |
| 100 | + gate | 0.66±0.08 | 2.07±0.32 | 0.77±0.08 | 0.76±0.09 | 2.34±0.17 | 1.64±0.14 |
| 100 | Local search | 0.56±0.08 | 0.19±0.07 | 0.52±0.09 | 0.34±0.05 | 1.48±0.23 | 1.50±0.20 |
| 100 | REA | 0.56±0.08 | 0.23±0.09 | 0.46±0.08 | 0.22±0.04 | 0.95±0.19 | 0.87±0.12 |
| 100 | shipping by LCB | 0.52±0.08 | 0.24±0.09 | 0.47±0.09 | 0.21±0.04 | 0.96±0.19 | 0.85±0.12 |
| 100 | + final top-5 | 0.44±0.08 | 0.35±0.11 | 0.41±0.08 | 0.24±0.05 | 1.05±0.18 | 0.77±0.11 |
| 100 | + gate | 0.67±0.10 | 0.93±0.31 | 0.63±0.10 | 0.48±0.09 | 1.49±0.21 | 1.09±0.16 |
| 100 | + gate (min. 2) | 0.53±0.07 | 0.96±0.32 | 0.66±0.10 | 0.52±0.10 | 1.55±0.23 | 1.24±0.21 |
| 100 | + gate (z = 2) | 0.74±0.07 | 2.30±0.49 | 0.94±0.09 | 0.79±0.12 | 2.64±0.21 | 2.00±0.21 |
| 100 | + 60% re-tests | 0.52±0.08 | 1.04±0.25 | 0.60±0.08 | 0.46±0.07 | 1.61±0.19 | 1.26±0.16 |
| 100 | TPE | 0.35±0.15 | 0.14±0.03 | 0.27±0.12 | 0.13±0.04 | 0.64±0.27 | 0.70±0.14 |
| 100 | shipping by LCB | 0.27±0.13 | 0.14±0.03 | 0.26±0.12 | 0.13±0.04 | 0.63±0.26 | 0.67±0.16 |
| 100 | + final top-5 | 0.43±0.16 | 0.17±0.11 | 0.26±0.16 | 0.14±0.05 | 0.92±0.29 | 0.73±0.22 |
| 100 | + gate | 0.43±0.12 | 0.26±0.17 | 0.46±0.19 | 0.20±0.08 | 1.52±0.52 | 0.79±0.28 |
| 100 | Iterate–test loop | 0.51±0.07 | 0.80±0.31 | 0.66±0.11 | 0.65±0.10 | 1.81±0.22 | 1.23±0.18 |
| 100 | without screening | 0.63±0.09 | 2.11±0.46 | 0.73±0.11 | 0.84±0.11 | 2.41±0.22 | 1.66±0.23 |
| 100 | UCB re-testing | 0.43±0.06 | 0.56±0.14 | 0.54±0.10 | 0.55±0.10 | 1.55±0.20 | 1.12±0.15 |
| 300 | Random search | 0.55±0.07 | 0.68±0.14 | 0.51±0.07 | 0.37±0.04 | 1.42±0.15 | 1.19±0.13 |
| 300 | + final top-5 | 0.44±0.08 | 0.73±0.15 | 0.37±0.06 | 0.37±0.04 | 1.45±0.13 | 1.02±0.10 |
| 300 | + gate | 0.39±0.06 | 0.67±0.15 | 0.46±0.07 | 0.37±0.04 | 1.47±0.14 | 1.02±0.10 |
| 300 | Local search | 0.49±0.07 | 0.12±0.04 | 0.36±0.07 | 0.14±0.03 | 0.46±0.11 | 0.80±0.11 |
| 300 | REA | 0.46±0.07 | 0.11±0.01 | 0.22±0.07 | 0.14±0.03 | 0.29±0.08 | 0.58±0.08 |
| 300 | shipping by LCB | 0.34±0.06 | 0.11±0.01 | 0.08±0.04 | 0.10±0.02 | 0.23±0.07 | 0.55±0.06 |
| 300 | + final top-5 | 0.26±0.04 | 0.14±0.00 | 0.03±0.02 | 0.08±0.02 | 0.19±0.06 | 0.34±0.04 |
| 300 | + gate | 0.31±0.04 | 0.17±0.05 | 0.16±0.07 | 0.11±0.03 | 0.31±0.10 | 0.38±0.07 |
| 300 | + gate (min. 2) | 0.32±0.05 | 0.19±0.06 | 0.18±0.06 | 0.11±0.04 | 0.31±0.10 | 0.44±0.08 |
| 300 | + gate (z = 2) | 0.34±0.04 | 0.52±0.21 | 0.31±0.08 | 0.23±0.05 | 1.04±0.18 | 0.79±0.12 |
| 300 | + 60% re-tests | 0.28±0.05 | 0.15±0.03 | 0.13±0.06 | 0.13±0.03 | 0.35±0.09 | 0.42±0.06 |
| 300 | TPE | 0.26±0.05 | 0.10±0.03 | 0.00±0.00 | 0.03±0.03 | 0.05±0.06 | 0.23±0.11 |
| 300 | shipping by LCB | 0.21±0.01 | 0.11±0.03 | 0.00±0.00 | 0.03±0.02 | 0.01±0.02 | 0.19±0.08 |
| 300 | + final top-5 | 0.24±0.03 | 0.12±0.02 | 0.01±0.02 | 0.01±0.01 | 0.01±0.02 | 0.22±0.09 |
| 300 | + gate | 0.29±0.11 | 0.14±0.00 | 0.01±0.02 | 0.04±0.03 | 0.29±0.20 | 0.35±0.05 |
| 300 | Iterate–test loop | 0.32±0.03 | 0.20±0.07 | 0.25±0.08 | 0.28±0.07 | 0.67±0.16 | 0.53±0.09 |
| 300 | without screening | 0.30±0.04 | 0.24±0.08 | 0.17±0.06 | 0.23±0.04 | 0.90±0.15 | 0.73±0.11 |
| 300 | UCB re-testing | 0.23±0.02 | 0.15±0.02 | 0.10±0.05 | 0.17±0.05 | 0.45±0.15 | 0.52±0.08 |
| 1,000 | Random search | 0.55±0.08 | 0.13±0.05 | 0.37±0.08 | 0.24±0.03 | 0.94±0.11 | 0.77±0.10 |
| 1,000 | + final top-5 | 0.49±0.09 | 0.12±0.02 | 0.17±0.06 | 0.19±0.02 | 0.81±0.07 | 0.59±0.07 |
| 1,000 | + gate | 0.23±0.03 | 0.14±0.05 | 0.10±0.04 | 0.21±0.03 | 0.83±0.09 | 0.60±0.07 |
| 1,000 | Local search | 0.55±0.09 | 0.12±0.04 | 0.36±0.08 | 0.10±0.02 | 0.35±0.07 | 0.57±0.08 |
| 1,000 | REA | 0.34±0.05 | 0.14±0.01 | 0.01±0.02 | 0.09±0.02 | 0.14±0.06 | 0.54±0.08 |
| 1,000 | shipping by LCB | 0.20±0.01 | 0.14±0.01 | 0.00±0.00 | 0.07±0.02 | 0.01±0.02 | 0.49±0.08 |
| 1,000 | + final top-5 | 0.22±0.00 | 0.13±0.01 | 0.00±0.00 | 0.01±0.00 | 0.00±0.00 | 0.21±0.05 |
| 1,000 | + gate | 0.23±0.01 | 0.14±0.00 | 0.01±0.01 | 0.03±0.01 | 0.00±0.00 | 0.19±0.04 |
| 1,000 | + gate (min. 2) | 0.22±0.01 | 0.14±0.00 | 0.00±0.00 | 0.02±0.01 | 0.01±0.02 | 0.16±0.03 |
| 1,000 | + gate (z = 2) | 0.23±0.01 | 0.14±0.00 | 0.03±0.02 | 0.05±0.02 | 0.09±0.04 | 0.22±0.03 |
| 1,000 | + 60% re-tests | 0.22±0.01 | 0.14±0.00 | 0.01±0.01 | 0.03±0.02 | 0.03±0.02 | 0.17±0.03 |
| 1,000 | TPE | 0.50±0.16 | 0.14±0.00 | 0.08±0.12 | 0.04±0.05 | 0.00±0.00 | 0.36±0.13 |
| 1,000 | shipping by LCB | 0.21±0.01 | 0.14±0.00 | 0.00±0.00 | 0.01±0.01 | 0.00±0.00 | 0.19±0.06 |
| 1,000 | + final top-5 | 0.22±0.00 | 0.14±0.01 | 0.00±0.00 | 0.00±0.01 | 0.00±0.00 | 0.13±0.06 |
| 1,000 | + gate | 0.26±0.04 | 0.14±0.00 | 0.00±0.00 | 0.00±0.01 | 0.05±0.09 | 0.27±0.06 |
| 1,000 | Iterate–test loop | 0.22±0.00 | 0.14±0.00 | 0.01±0.01 | 0.15±0.04 | 0.25±0.10 | 0.19±0.05 |
| 1,000 | without screening | 0.22±0.01 | 0.14±0.00 | 0.00±0.00 | 0.07±0.03 | 0.11±0.07 | 0.23±0.04 |
| 1,000 | UCB re-testing | 0.22±0.01 | 0.14±0.00 | 0.00±0.00 | 0.06±0.03 | 0.01±0.01 | 0.19±0.05 |

**Table A5:** Primary comparisons at 1,000 runs. Mean paired difference in regret (pp; negative favours the gate), Wilcoxon signed-rank P, Holm-adjusted P within the primary family of nine held-out MLP tests, and Holm-adjusted P over all 18 tests including the secondary NAS-Bench-201 tests (100 paired runs per landscape; 20 for TPE).

| Comparison | Landscape | Diff. (pp) | P | P (Holm, MLP) | P (Holm, all) |
|---|---|---|---|---|---|
| REA + gate vs REA | MLP-digits | -0.118 | 2.3e-05 | 0.00016 | 0.00032 |
| REA + gate vs REA | MLP-letter | +0.009 | 0.014 | 0.072 | 0.11 |
| REA + gate vs REA | MLP-fashion | -0.005 | 0.71 | 1 | 1 |
| REA + gate vs REA | NB201-cifar10 | -0.061 | 3.3e-08 | – | 5.3e-07 |
| REA + gate vs REA | NB201-cifar100 | -0.142 | 5.5e-05 | – | 0.00071 |
| REA + gate vs REA | NB201-ImageNet16-120 | -0.357 | 2.5e-11 | – | 4.4e-10 |
| RS + gate vs RS | MLP-digits | -0.324 | 4.7e-11 | 4.2e-10 | 7.9e-10 |
| RS + gate vs RS | MLP-letter | +0.003 | 0.76 | 1 | 1 |
| RS + gate vs RS | MLP-fashion | -0.269 | 4.9e-08 | 3.9e-07 | 7.3e-07 |
| RS + gate vs RS | NB201-cifar10 | -0.037 | 0.00043 | – | 0.0048 |
| RS + gate vs RS | NB201-cifar100 | -0.110 | 0.0029 | – | 0.029 |
| RS + gate vs RS | NB201-ImageNet16-120 | -0.169 | 0.0001 | – | 0.0012 |
| TPE + gate vs TPE | MLP-digits | -0.242 | 0.0056 | 0.034 | 0.05 |
| TPE + gate vs TPE | MLP-letter | +0.000 | 1 | 1 | 1 |
| TPE + gate vs TPE | MLP-fashion | -0.084 | 0.18 | 0.72 | 1 |
| TPE + gate vs TPE | NB201-cifar10 | -0.041 | 0.072 | – | 0.5 |
| TPE + gate vs TPE | NB201-cifar100 | +0.048 | 0.32 | – | 1 |
| TPE + gate vs TPE | NB201-ImageNet16-120 | -0.083 | 0.29 | – | 1 |

**Table A6:** HPOBench tabular MLP benchmark at 200 training runs. Mean over eight datasets (each the mean of five folds) of the regret and of the overestimate of the shipped model, scored on the two held-out runs and benchmark-style (against the mean of the three runs the search drew from); ranks by regret; 95% confidence half-widths across datasets; runs per strategy in total; share of tests that re-used a run.

| Strategy | Regret | Overest. | Rank | Regret | Overest. | Rank | Runs | Re-used |
|---|---|---|---|---|---|---|---|---|
| TPE + final top-5 | 1.95±0.76 | 1.17 | 1 | 0.98±0.44 | 0.54 | 1 | 80 | 18% |
| TPE + gate | 2.01±0.77 | 0.99 | 2 | 1.03±0.47 | 0.35 | 4 | 80 | 48% |
| TPE | 2.07±0.89 | 1.58 | 3 | 1.03±0.44 | 0.88 | 3 | 80 | 1% |
| SMAC3 | 2.11±0.74 | 0.77 | 4 | 1.00±0.37 | 0.00 | 2 | 40 | 0% |
| RS + gate | 2.15±0.93 | 0.95 | 5 | 1.22±0.63 | 0.36 | 7 | 320 | 36% |
| REA + gate | 2.24±0.91 | 1.06 | 6 | 1.11±0.52 | 0.27 | 5 | 320 | 52% |
| REA + final top-5 | 2.26±0.99 | 1.87 | 7 | 1.28±0.59 | 1.23 | 10 | 320 | 15% |
| REA | 2.29±1.00 | 2.80 | 8 | 1.24±0.47 | 2.09 | 8 | 320 | 0% |
| RS + final top-5 | 2.35±0.92 | 1.39 | 9 | 1.47±0.55 | 0.84 | 12 | 320 | 15% |
| Random search | 2.37±1.08 | 2.51 | 10 | 1.53±0.74 | 2.02 | 13 | 320 | 0% |
| UCB re-testing | 2.44±1.10 | 1.15 | 11 | 1.15±0.59 | 0.20 | 6 | 320 | 56% |
| Iterate–test loop | 2.48±1.05 | 1.11 | 12 | 1.28±0.57 | 0.25 | 9 | 320 | 49% |
| Local search | 2.56±1.09 | 2.91 | 13 | 1.46±0.69 | 2.15 | 11 | 320 | 0% |
| GP-BO | 2.62±1.15 | 1.27 | 14 | 1.55±0.76 | 0.54 | 14 | 40 | 32% |

**Table A7:** Cross-fitted truth on the MLP landscapes at 1,000 runs. Regret (pp) with each block of 8 of the 24 runs as the truth (block 0: the original runs, as in the main text; 100 runs per strategy and landscape, 20 for TPE; blocks 1 and 2: 34 runs, 7 for TPE), mean over the three blocks, mean overestimate over the blocks, and share of tests in blocks 1–2 that re-used a run.

| Strategy | Block 0 | Block 1 | Block 2 | Mean | Overest. | Re-used |
|---|---|---|---|---|---|---|
| Random search | 0.352 | 0.465 | 0.345 | 0.387 | 0.713 | 0% |
| RS + gate | 0.155 | 0.200 | 0.115 | 0.157 | 0.238 | 11% |
| RS + final top-5 | 0.261 | 0.356 | 0.264 | 0.294 | 0.243 | 12% |
| Local search | 0.343 | 0.401 | 0.384 | 0.376 | 0.714 | 0% |
| REA | 0.163 | 0.322 | 0.247 | 0.244 | 0.263 | 9% |
| REA + gate | 0.125 | 0.057 | 0.097 | 0.093 | 0.070 | 42% |
| REA + final top-5 | 0.117 | 0.051 | 0.084 | 0.084 | 0.058 | 22% |
| TPE | 0.243 | 0.519 | 0.292 | 0.351 | 0.384 | 31% |
| TPE + gate | 0.134 | 0.054 | 0.103 | 0.097 | 0.057 | 47% |
| TPE + final top-5 | 0.118 | 0.094 | 0.081 | 0.098 | 0.062 | 39% |
| Iterate–test loop | 0.123 | 0.073 | 0.085 | 0.094 | 0.063 | 45% |
| UCB re-testing | 0.121 | 0.071 | 0.093 | 0.095 | 0.063 | 61% |

**Table A8:** SMAC and GP-BO on the MLP landscapes. Mean over the three MLP landscapes (held-out truth) of regret, overestimate and deployment regret (pp) at 100 and 300 training runs, with the other strategies from the main comparison at the same budgets (SMAC 10, GP-BO 20 runs per landscape).

| Strategy | Regret | Overest. | Deploy. | Regret | Overest. | Deploy. |
|---|---|---|---|---|---|---|
| Random search | 1.093 | 0.488 | 0.982 | 0.577 | 0.587 | 0.535 |
| RS + gate | 1.167 | 0.191 | 1.037 | 0.507 | 0.261 | 0.467 |
| REA | 0.416 | 0.546 | 0.385 | 0.263 | 0.455 | 0.218 |
| REA + gate | 0.743 | 0.220 | 0.661 | 0.213 | 0.239 | 0.202 |
| TPE | 0.254 | 0.333 | 0.217 | 0.120 | 0.207 | 0.140 |
| TPE + gate | 0.384 | 0.175 | 0.294 | 0.148 | 0.172 | 0.160 |
| Iterate–test loop | 0.655 | 0.183 | 0.586 | 0.258 | 0.202 | 0.218 |
| UCB re-testing | 0.510 | 0.153 | 0.436 | 0.162 | 0.196 | 0.160 |
| SMAC3 | 0.624 | 0.248 | 0.585 | 0.315 | 0.298 | 0.296 |
| GP-BO | 0.829 | 0.125 | 0.695 | 0.755 | 0.096 | 0.650 |
