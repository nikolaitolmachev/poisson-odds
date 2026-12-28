English | [Русский](README.ru.md)

<h1 align="center">Poisson Odds</h1>

<p align="center">
  <a href="https://pypi.org/project/poisson-odds/">
    <img src="https://img.shields.io/pypi/v/poisson-odds" alt="PyPI">
  </a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-blue" alt="Python 3.11+">
  <a href="https://github.com/nikolaitolmachev/poisson-odds/actions/workflows/tests.yml">
    <img src="https://github.com/nikolaitolmachev/poisson-odds/actions/workflows/tests.yml/badge.svg" alt="Python Tests">
  </a>
</p>

A Python library for calculating sports betting probabilities and fair odds using the Poisson distribution.

Poisson Odds calculates **moneyline (1X2), handicaps, and over/under totals** based on team qualities. 
Team qualities can be estimated using expected goals (xG), historical scoring averages, or other performance metrics suitable for modeling scoring rates.

## Installation

Install Poisson Odds from [PyPI](https://pypi.org/project/poisson-odds/) using pip:

```bash
pip install poisson-odds
```

**Requirements:** Python 3.11 or newer.


## Usage

Initialize the Poisson model with two positive numeric values representing the teams' qualities — their expected goals per match:

```python
from poisson_odds import Poisson

model = Poisson(1.1, 2.1)
```

### Moneyline (1X2)

Get the fair odds for a home win, draw, and away win in regulation time:

```python
print(model.moneyline)
```

Output:

```text
1-X-2: 5.224-4.867-1.658
```

### Handicaps

Calculate fair odds for handicap betting markets, including Asian handicaps:

```python
handicaps = model.calculate_handicap_odds_by_poisson()

print(handicaps[1.5])
```

Output:

```text
1.5: 1.593 / 2.686
```

The result shows the handicap line followed by the fair odds for the home and away teams, respectively.

### Totals (Over/Under)

Calculate fair odds for total goals betting markets, including Asian totals:

```python
totals = model.calculate_total_odds_by_poisson()

print(totals[2.75])
```

Output:

```text
Over/Under 2.75: 1.747 / 2.339
```

The result shows the total goals line followed by the fair odds for Over and Under, respectively.

### Settlement Probabilities

Calculate the probabilities of individual settlement outcomes for handicap and total lines:

```python
print(model.calculate_total_settlement_probabilities(2.25, "under"))
```

Output:

```text
SettlementProbabilities(full_win=0.1712012567091381, half_win=0.20870248436923503, push=0.0, half_loss=0.0, full_loss=0.6200962589080705)
```

The same functionality is available for handicap lines:

```python
model.calculate_handicap_settlement_probabilities(-1.25, "home")
```

The returned object also provides a `fair_odds` property calculated from the settlement probabilities.


## Conventions and Limitations

- **Model.** Goals are modeled using independent Poisson distributions, with team qualities representing expected goals. Moneyline odds refer to regulation time.
- **Handicaps.** Handicap lines are expressed from the home team's perspective. The away team receives the opposite line.
- **Line types.** Whole (`2.0`), half (`2.5`), and quarter (`2.25`, `2.75`) lines are supported. Quarter lines split the stake between the adjacent whole and half lines.
- **Fair odds.** Calculated from settlement probabilities without a bookmaker margin. For lines with possible refunds, inverse odds do not represent the unconditional win probability.
- **Line filtering.** By default, a line is returned only when both sides have odds of at least 1.25.
- **Numerics.** Team qualities must be greater than 0 and no greater than 100. The score range is determined adaptively with a probability tail tolerance of `1e-10`. Public market odds are rounded to three decimal places.


## Probability Table

Display the Poisson probability distribution for both teams, including the probabilities of matching scores:

```python
model.print_probability_table_goal_draws()
```

![Poisson Probability Table](https://raw.githubusercontent.com/nikolaitolmachev/poisson-odds/master/assets/prob_table.png)


## Demo Project

Explore the [Poisson Odds Demo](https://github.com/nikolaitolmachev/poisson-odds-demo), a practical example of using 
the library to analyze NHL betting odds and compare them with probabilities calculated from expected goals (xG).


## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
