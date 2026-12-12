# Synthetic Crowd: 2026 Midterm

**An AI crowd built from 60,000 real survey respondents landed within 0.6 points of the 2026 national House vote. The polling average missed by 5.3.**

I took 60,000 real survey respondents, had an AI answer as 6,000 of them after reading the news from the months before Election Day, and used that to work out how the whole country would vote for the U.S. House in the 2026 midterm. Then I scored the answer against the real result and against the polls.

I built this in December 2026, after the election, as a test of the method on a finished election. It is not a forecast made ahead of time. To keep the test clean, I fixed the method in public before the run. [METHODOLOGY.md](METHODOLOGY.md) was published as the release `method_lock`, and every result below was added after it. The code and the method did not change in between.

## The result

Democrats won the national House vote by 14.4 points.

![Bar chart of the Democratic lead in the 2026 national House vote. Actual result 14.4. This model 15.0. Polls 9.1. Special elections alone 10.4. The usual midterm swing 4.2.](charts/result_2026.svg)

| Forecast | Democratic lead | Miss |
|---|---|---|
| **This model** | **15.0** | **0.6** |
| Polls | 9.1 | 5.3 |
| Special elections alone | 10.4 | 4.0 |
| The usual midterm swing | 4.2 | 10.2 |

The model came closer than every benchmark I tested. The polling average was off by more than eight times as much. All leads are in points of the vote for the two big parties.

## The same test on past midterms

Each past year is scored as if it had not happened yet. Its turnout comes from the mood rule, and its correction is learned from the other three years.

![Bar chart of how far off this model and the polls were in each midterm from 2010 to 2026, in points.](charts/past_midterms.svg)

| Year | Actual | This model | Model miss | Polls | Polls miss | Closer |
|---|---|---|---|---|---|---|
| 2010 | R by 6.9 | R by 5.5 | 1.4 | R by 10.2 | 3.3 | Model |
| 2014 | R by 6.0 | R by 6.9 | 0.9 | R by 2.7 | 3.3 | Model |
| 2018 | D by 8.8 | D by 9.6 | 0.8 | D by 7.9 | 0.8 | Level |
| 2022 | R by 2.8 | R by 1.4 | 1.3 | R by 2.7 | 0.1 | Polls |

The model's average miss was 1.1 points. The polls' was 1.9. Across all five midterms, the model was closer than the polls in three and level in one.

The AI has read about these four elections, so I treat them as a consistency check. 2026 is the real test.

## Where the accuracy comes from

The model is built in layers, and each one moves the answer closer.

| Layer | Democratic lead | Miss |
|---|---|---|
| AI voters with the turnout model | 9.8 | 4.6 |
| Plus the correction learned from four past midterms | 15.0 | 0.6 |

The AI voters with the turnout model were already closer than the polls. The correction did the rest. It measures how far AI voters fell short in 2010, 2014, 2018 and 2022 for each point of special election swing, and adds that back. In 2026 that was 0.376 points for each of 13.8 points of swing, or 5.2 points.

## What the AI voters add

I added this check after the run, so it is not part of the locked method. It keeps the same people, the same turnout model and the same correction, and swaps only where the vote comes from.

**Reading the news is worth about 6 points.** These are the 2026 numbers before any correction.

| Where the vote comes from | Democratic lead | Miss |
|---|---|---|
| Plain rule: everyone votes as they did for president in 2024 | 3.4 | 11.0 |
| AI voters without the news | 4.1 | 10.3 |
| **AI voters with the news** | **10.0** | **4.4** |

Without the news, the AI voters behave like the plain rule. With it, the same 1,000 voters move 6 points toward the real result.

**With the correction, this model is the only version that is close in every midterm.**

| Where the vote comes from | Added by the correction | 2026 | 2026 miss | Average miss, 2010 to 2022 |
|---|---|---|---|---|
| **AI voters (this model)** | **5.2** | **15.0** | **0.6** | **1.1** |
| Plain rule: last presidential vote | 7.9 | 11.3 | 3.1 | 1.6 |
| Plain rule: party | 9.9 | 14.1 | 0.3 | 3.9 |

The party rule has Democrats and people who lean Democratic vote Democratic, Republicans and people who lean Republican vote Republican, and everyone else split evenly. It lands close in 2026 but misses the past midterms by 3.9 points on average, and it needs almost 10 points of correction to get there. The AI voters need the least correction and hold up in both columns. As above, the past midterms are a consistency check.

## Why the result holds up

* **The method was locked first.** GitHub stamped the lock before the first step of the run started. The logs in `run_logs` carry the start and end time of every step.
* **The AI did not know the outcome.** Asked ten times what happened in the November 2026 midterms, it answered UNKNOWN all ten times. Given the 2026 news with every name, place, date and number removed and asked to call the House vote itself, it said Democrats by about 7. The model's 15.0 did not come from the AI's memory.
* **The 2026 result was never used to fit anything.** Every rule in the model is learned from 2010 to 2022. The 2026 result is read only at the end, to score.
* **The answer is stable.** Redraw the voters 300 times and 9 in 10 of the redraws land between 14.8 and 15.3. Drop any one of the four past midterms from the learning and it stays between 14.9 and 15.2.
* **The turnout rule earned its place.** I tested eight ways of reading the mood of the year on past midterms. The one fixed in the method was the most accurate. In 2026, seven of the eight land within 3.5 points of the real result.
* **The run was clean.** 18,000 AI voter answers across the test, the practice runs and the main run. Every one could be read and none were refused. 

## How it works

1. **The people.** 60,000 Americans from the 2024 Cooperative Election Study, each turned into a short description.
2. **Asking.** The AI answers as 6,000 of them: the chance they vote, and the chance they vote Democratic.
3. **Everyone else.** A statistical model fills in an answer for the rest from their traits.
4. **Who shows up.** Turnout comes from real voting records in past midterms. The model put 2026 turnout at 53 percent.
5. **The mood of the year.** Turnout is tilted toward the side that is more fired up, measured from special elections and from early voting in North Carolina. For 2026 the model expected 2024 Harris voters to turn out at a rate about 12 percent higher than 2024 Trump voters.
6. **The correction.** The same exercise on four past midterms shows how far AI voters fall short, and that amount is added back.

The full method and the formula are in [METHODOLOGY.md](METHODOLOGY.md).

## What AI voters get right, and what the model adds

I ran a controlled test. 600 AI voters read the same quiet, invented news five times. The only thing that changed was the president's approval rating.

| Approval | AI voters, swing for the president's party | Usual swing in real midterms |
|---|---|---|
| 36% | 1.9 against | 12.7 against |
| 42% | 1.1 in favor | 10.1 against |
| 48% | 2.4 in favor | 7.6 against |
| 54% | 5.6 in favor | 5.0 against |
| 60% | 6.6 in favor | 2.4 against |

AI voters follow the president's approval at close to the real rate: 0.36 points for each approval point, against 0.43 in real midterms. What they do not pick up is the usual midterm swing against the president's party. That is the kind of gap the correction layer is there for, and it is why the model does not rely on AI voters alone.

Reading the real 2026 news moved the average AI voter 2.8 points toward the Democrats. 1,000 voters were asked both with and without it.

## Run it yourself

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python steps/0_nc_early_vote.py
```

Then the other steps in the order listed in [METHODOLOGY.md](METHODOLOGY.md). Steps 1 to 4 need an Anthropic API key in a file named `.env` and they cost money.

You also need the files that are too big for this repository: the survey file, the three North Carolina voter files and the raw early voting files. `FINGERPRINTS.txt` lists each one with a SHA256 fingerprint so you can check you have the same copy.

AI answers are not exactly repeatable, so a new run will give slightly different numbers. Every answer from this run is saved in `results`.

## What is in here

| Folder or file | What it is |
|---|---|
| `METHODOLOGY.md` | The method, locked before the run |
| `crowd`, `steps` | The code |
| `tests` | Tests for the core logic. Run them with `pytest`. No AI calls and no survey file needed |
| `data` | The inputs, including the official 2026 results used for scoring |
| `results` | Every AI answer and every number from this run, for all the steps listed in the method |
| `run_logs` | What each step printed, with start and end times |
| `charts` | The two charts on this page |
| `FINGERPRINTS.txt` | Fingerprints of every file the run used |

## License

The code is under the MIT license. Text taken from Wikipedia in `data` stays under CC BY-SA 4.0.
