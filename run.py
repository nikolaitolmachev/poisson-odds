from poisson_odds.poisson import Poisson


if __name__ == '__main__':
    test = Poisson(1.1, 2.1)

    test.print_probability_table_goal_draws()
    print()

    print(test.moneyline)
    # 1-X-2: 5.224-4.867-1.658
    print()

    handicaps = test.calculate_handicap_odds_by_poisson()
    print('\n'.join([str(items) for key, items in handicaps.items()]))
    print()
    # ...
    # 0.75: 2.229 / 1.814
    # 1.0: 1.938 / 2.066
    # 1.25: 1.727 / 2.376
    # 1.5: 1.593 / 2.686
    # ...

    totals = test.calculate_total_odds_by_poisson()
    print('\n'.join([str(items) for key, items in totals.items()]))
    # ...
    # Over/Under 2.75: 1.747 / 2.339
    # Over/Under 3: 1.956 / 2.046
    # Over/Under 3.25: 2.236 / 1.809
    # Over/Under 3.5: 2.516 / 1.66
    # ...
