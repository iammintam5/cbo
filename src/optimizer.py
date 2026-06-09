def choose_lowest_cost(results):
    return min(results, key=lambda r: r["total_cost"])


def choose_fastest(results):
    return min(results, key=lambda r: r["runtime"])