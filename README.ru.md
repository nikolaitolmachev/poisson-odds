[English](README.md) | Русский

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

Библиотека Python для расчёта вероятностей и справедливых букмекерских коэффициентов на основе распределения Пуассона.

Poisson Odds рассчитывает **коэффициенты на исход матча (1X2), форы и тоталы** с учётом показателей силы команд. 
Эти показатели можно оценивать с помощью ожидаемых голов (xG), средней результативности за предыдущие матчи или других характеристик, 
подходящих для моделирования количества забитых голов.

---

## Установка

Установите Poisson Odds из [PyPI](https://pypi.org/project/poisson-odds/) с помощью pip:

```bash
pip install poisson-odds
```

**Требования:** Python 3.11 или новее.

---

## Использование

Создайте модель Пуассона, указав два положительных числовых значения, характеризующих силу команд:

```python
from poisson_odds import Poisson

model = Poisson(1.1, 2.1)
```

### Исход матча (1X2)

Получите справедливые коэффициенты на победу хозяев, ничью и победу гостей:

```python
print(model.moneyline)
```

Результат:

```text
1-X-2: 5.291-4.878-1.669
```

### Форы

Рассчитайте справедливые коэффициенты на форы, включая азиатские:

```python
handicaps = model.calculate_handicap_odds_by_poisson()

print(handicaps[1.5])
```

Результат:

```text
1.5: 1.582 / 2.717
```

В результате отображаются значение форы и соответствующие коэффициенты на хозяев и гостей.

### Тоталы (больше/меньше)

Рассчитайте справедливые коэффициенты на тоталы голов, включая азиатские:

```python
totals = model.calculate_total_odds_by_poisson()

print(totals[2.75])
```

Результат:

```text
Over/Under 2.75: 1.788 / 2.333
```

В результате отображаются значение тотала и соответствующие коэффициенты на больше и меньше.

---

## Таблица вероятностей

Выведите таблицу вероятностей забить определённое количество голов для каждой команды, а также вероятностей одинакового счёта.

```python
model.print_probability_table_goal_draws()
```

![Таблица вероятностей Пуассона](https://raw.githubusercontent.com/nikolaitolmachev/poisson-odds/master/assets/prob_table.jpg)

---

## Демонстрационный проект

Ознакомьтесь с [Poisson Odds Demo](https://github.com/nikolaitolmachev/poisson-odds-demo) — примером использования 
библиотеки для анализа букмекерских коэффициентов на матчи НХЛ и сравнения их с коэффициентами, 
рассчитанными на основе ожидаемых голов (xG).

---

## Лицензия

Проект распространяется по лицензии MIT. Подробнее — в файле [LICENSE](LICENSE).