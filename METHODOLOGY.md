# Synthetic Crowd: 2026 Midterm

## The method, locked before the run

This file fixes the question, the method, the formula, the inputs, and the way the answer gets scored, and ensures they are not tuned after running the model and looking at its results. The results are added in later commits, so the history of this repository shows which came first. The lock date is the date of this commit and of the GitHub release named `method_lock`.

## What this lock shows and what it does not

It shows order. The method, the code and the inputs were set first. The run that produced the published results came after. If anything in the method or the code has to change after this commit, the change is its own commit with a note saying why, and the results page says so too.

It does not make this a forecast made ahead of time. Election day was November 3, 2026, and I built this project in December 2026. This is a test after the fact. The official result sits in the `data` folder because the last steps need it to score the answer. The steps that question the AI voters never open it.

## The question

If you build a crowd of AI voters out of real survey respondents and show them only the news from before election day, how close do they land to the national vote for the U.S. House in the 2026 midterm? And do they land closer than the polls did?

## The idea in plain words

1. **The people.** I start from the 60,000 Americans who took the Cooperative Election Study in 2024. Each one has a survey weight, so the group adds up to the country. Everyone is made two years older. Each person is turned into a short description: age, race, sex, state, schooling, work, income, family, home, union, church, party, political views, how closely they follow the news, and how they voted for president in 2024.

2. **Asking the AI.** 6,000 of them are picked at random. For each one, the AI reads the description and a list of news from July 1 to November 1, 2026, and answers as that person. It gives two numbers from 0 to 100: the chance they vote, and the chance they vote for the Democrat if they do. 1,000 of the 6,000 are also asked without the news, to see how much the news moves the answers.

3. **From 6,000 to everyone.** A simple statistical model learns how the answers go with a person's traits and fills in an answer for all 60,000.

4. **Who shows up.** The AI does not decide turnout. A separate model learns voting habits from the 2010, 2014, 2018 and 2022 midterms, using survey respondents whose turnout was checked against official records.

5. **The mood of the year.** Some years one side is more fired up than the other. I measure that as the turnout balance: turnout among people who voted Democratic for president last time, divided by turnout among people who voted Republican. The target for 2026 comes from two things that were known before election day. One is how Democrats did in special elections compared with the last presidential result in the same places. The other is early voting by party in North Carolina. Turnout is then nudged, Democrats one way and Republicans the other, until the balance hits the target.

6. **What the AI voters miss.** I run the same exercise on the four past midterms with 2,000 AI voters each, using the turnout that really happened in those years. The gap between those runs and the real results, set against the special election swing of each year, gives a correction rate. That rate times the 2026 swing is added to the 2026 number.

## The formula

```
People      60,000 respondents from 2024, each with a survey weight w and a 2024 presidential vote.

p           Chance a person votes Democratic.
            6,000 people are asked. Their answers d are spread to everyone
            with a ridge regression on 17 traits:
            logit(d) = traits · β      then for everyone      p = sigmoid(traits · β)

h           Chance a person votes, from habit.
            Logistic regression on checked turnout in 2010, 2014, 2018 and 2022.
            Each year counts the same.

T           The turnout balance to aim for.
            balance = turnout of last time's Democratic voters / turnout of last time's Republican voters
            S = exp(a + b × swing)                     line fitted on the four past midterms
            N = balance(2022) × NC(2026) / NC(2022)    NC is North Carolina's early vote ratio
            T = sqrt(S × N)

t           Chance a person votes, after the mood dial.
            t = sigmoid( logit(h) + side × e / 2 )
            side is +1 for a 2024 Democratic voter, -1 for a Republican voter, 0 for everyone else
            e is solved so that the balance of t equals T

raw         100 × Σ w·t·(2p - 1) / Σ w·t

rate        Σ gap × swing / Σ swing²      over 2010, 2014, 2018 and 2022
            gap = the actual result minus the practice run for that year,
            with turnout set to what really happened

House lead  raw + rate × swing(2026)
```

`swing` is the average of how far Democrats ran ahead of or behind the last presidential result in special elections for Congress, plus the Virginia and New Jersey governor races held the year before the midterm.

## How the answer is scored

The official number is the Democratic lead in the national House vote, counted as a share of the votes for the two big parties: 100 × (D - R) / (D + R). The miss is the model's number minus the official one.

The same miss is worked out for four simple yardsticks:

* the polling average, five trackers as they stood on November 1, 2026
* special elections alone
* the usual midterm swing against the president's party
* a repeat of 2022

The polls are my main yardstick. If the model misses by more than the polling average did, the results page says so at the top.

## What gets reported no matter how it looks

* The headline number, its miss, and the four yardsticks.
* A 9 in 10 range from redrawing the voters 300 times, and the number again with each past midterm left out of the learning.
* The four past midterms, each handled as if it had not happened yet.
* Step 1, which checks whether the AI already knows who won. It is asked ten times what happened in the November 2026 midterms and told to answer UNKNOWN if it does not know. If it names the winner and the margin, I will say that the main test was not blind. The same step strips every name, place, date and number out of each year's news and asks the AI to guess the year and the result.
* Step 2, a test with invented news where only the president's approval rating changes, to see whether AI voters react the way real voters have in the past. This is a check. It does not feed the final number.
* Step 6, the 2026 Senate and governor races, state by state. A race counts only if the Democrat and the Republican were the top two with at least 85 percent of the vote.
* Steps 7a and 7b, which try eight different ways of setting the mood of the year. The one in the formula above, special elections averaged with North Carolina early voting, is the one the headline uses. That stays true even if another rule does better on past midterms. If one does, I report it and show what it would have given.
* How many AI answers could not be read or were refused, and what the AI calls cost.

## Fixed settings

| Setting | Value |
|---|---|
| AI model | `claude-opus-5-5` |
| Effort setting | low for the voters, medium for rewriting the news in step 1 |
| Voters asked for 2026 | 6,000, random seed 3 |
| Asked again without the news | 1,000 of the 6,000 |
| Practice runs | 2,000 voters for each of 2010, 2014, 2018 and 2022, seed equal to the year |
| Invented news test | 600 voters at approval of 36, 42, 48, 54 and 60 percent, seed 11 |
| Range | 300 redraws, seed 5 |
| Spending limits | $6, $16, $20 and $50 for steps 1 to 4 |

The exact question each AI voter gets:

```
You are answering a short survey. Answer as the person described, not as an assistant.
{the person's description}
The general election for the U.S. House of Representatives is on November 3, 2026.
On a scale of 0 to 100, what is the chance you vote in that election? And if you do vote, what is the chance you vote for the Democratic candidate rather than the Republican candidate in your district?
Reply with JSON only and nothing else: {"p_vote": 0, "p_dem": 0}
```

An answer that cannot be read is left out, and a refusal counts as no answer.

## The order of the run

1. Steps 0, 0b and 0c build the early voting and turnout inputs. No AI calls.
2. Steps 1, 2, 3 and 4 question the AI.
3. Steps 5, 6, 7a and 7b work out the numbers. No AI calls.

The AI steps run once. Every answer is saved the moment it arrives, so if a step stops halfway it picks up where it left off and no saved answer is asked for twice.

## The inputs

| What | Where it comes from |
|---|---|
| The people | Cooperative Election Study, cumulative file 2006 to 2025 |
| News for 2026 | Wikipedia, "2026 in the United States", the version that was live the night before the election (November 2, 2026, 21:52 UTC). Anything about polls, forecasts, betting odds or approval ratings is removed so the AI voters cannot copy the polls. |
| News for 2022 | The same page for 2022, the version that was live the night before that election |
| News for 2010, 2014 and 2018 | The Wikipedia pages as they read in mid 2026, because the versions from election time were too thin to use. These carry hindsight. |
| Special elections | Vote counts from Wikipedia. The 2026 numbers come from page versions that were live before November 3, 2026. |
| Polls | For 2026, five trackers as listed on Wikipedia on November 2, 2026. For past midterms, the final RealClearPolitics averages from Internet Archive copies. |
| Past House results | Wikipedia |
| Presidential approval | Gallup |
| North Carolina early voting | State Board of Elections voter history files, which carry voter ID numbers and no names. Older copies come from the Internet Archive. |
| Early voting in other states | US Elections Project, the ElectIndex collection on GitHub, state election board files, and Ballot Access News for registration |
| Official 2026 results | Wikipedia, read on December 9, 2026. Some races were still being counted. |

Text taken from Wikipedia is used under the CC BY-SA 4.0 license.

Some files are not in this repository. The survey file and the three North Carolina voter files are too big for GitHub, and the raw early voting files are saved copies of other people's pages. `FINGERPRINTS.txt` lists a SHA256 fingerprint for every file the run uses, in the repository or not, so anyone who downloads the same files can check they match.

Three small files in `data` are written by steps 0, 0b and 0c. They are not in this commit. The run creates them.

## Limits I know about going in

* Four past midterms is a small base for learning the correction rate and the special election line.
* The AI remembers the past midterms, so the practice runs are not blind tests of the AI. Step 1 measures how much it remembers.
* Three of the four past news lists carry hindsight.
* The AI voters were asked about the House. Step 6 compares them with Senate and governor races anyway, so it tests the mood in each state and not the candidates.
* The official count was not final when the results file was made.
* AI answers are not exactly repeatable. Asking again would give slightly different answers, so every answer from this run is saved in full in the `results` folder.
