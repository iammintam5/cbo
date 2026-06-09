from metadata import METADATA, COST
from optimizer import choose_lowest_cost, choose_fastest
from plans import ParallelSemiJoin, SemiJoin, ShipWholeTable
from simulator import simulate_runtime


# ============================================================
# CHỈNH THÔNG SỐ DEMO Ở ĐÂY
# ============================================================
# Case tốt cho Semi-Join       : SELECTIVITY = 0.10
# Case selection yếu           : SELECTIVITY = 0.90 hoặc 0.95
# Case gần như không lọc được  : SELECTIVITY = 1.00
# ============================================================

SELECTIVITY = 0.10


def bytes_to_mb(value):
    return value / 1_000_000


def fmt_int(value):
    if value is None:
        return "-"
    return f"{int(value):,}"


def print_query():
    print("""
===== Global Query =====

SELECT *
FROM Users U
JOIN Posts P
ON U.user_id = P.user_id
WHERE U.country = 'VN';
""")


def print_metadata():
    print("===== Metadata =====")
    print(f"Users                     : {METADATA['users_card']:,} records at {METADATA['users_site']}")
    print(f"Posts                     : {METADATA['posts_card']:,} records at {METADATA['posts_site']}")
    print(f"User record size          : {METADATA['user_size']} bytes")
    print(f"Post record size          : {METADATA['post_size']} bytes")
    print(f"User ID size              : {METADATA['user_id_size']} bytes")
    print(f"Page size                 : {METADATA['page_size']} bytes")
    print(f"Avg posts/selected user   : {METADATA['avg_posts_per_selected_user']}")
    print(f"Selection selectivity     : {SELECTIVITY:.2f}")
    print()
    print("Cost constants:")
    print(f"C_cpu = {COST['C_cpu']}")
    print(f"C_io  = {COST['C_io']}")
    print(f"C_msg = {COST['C_msg']}")
    print(f"C_tr  = {COST['C_tr']}")
    print()


def print_decomposition():
    print("""
===== Query Decomposition / Relational Algebra =====

Naive global expression:
  sigma_{country='VN'}(Users JOIN Posts)

Optimized expression:
  U_prime = sigma_{country='VN'}(Users)
  K       = pi_{user_id}(U_prime)
  P_prime = Posts SEMI_JOIN K
  Result  = U_prime JOIN P_prime

Localization:
  - Users nằm ở SiteA.
  - Posts nằm ở SiteB.
  - Predicate country='VN' được push down xuống SiteA.
  - Semi-Join chỉ gửi user_id sang SiteB thay vì gửi toàn bộ bảng.
  - SiteB chỉ gửi matching Posts về SiteA.
""")


def print_table(results):
    print("===== Execution Plan Cost Estimation =====")
    print("-" * 138)
    print(
        f"{'Plan':28}"
        f"{'#inst':>14}"
        f"{'#ios':>10}"
        f"{'#msgs':>8}"
        f"{'Bytes(MB)':>12}"
        f"{'CPU Cost':>12}"
        f"{'I/O Cost':>12}"
        f"{'Msg Cost':>12}"
        f"{'Tr Cost':>12}"
        f"{'Total Cost':>14}"
        f"{'Runtime(s)':>12}"
    )
    print("-" * 138)

    for r in results:
        print(
            f"{r['plan']:28}"
            f"{r['cpu']:14,.0f}"
            f"{r['ios']:10,.0f}"
            f"{r['msgs']:8}"
            f"{bytes_to_mb(r['bytes']):12.2f}"
            f"{r['cpu_cost']:12,.2f}"
            f"{r['io_cost']:12,.2f}"
            f"{r['msg_cost']:12,.2f}"
            f"{r['transfer_cost']:12,.2f}"
            f"{r['total_cost']:14,.2f}"
            f"{r['runtime']:12.3f}"
        )
    print("-" * 138)
    print()


def print_detailed_breakdown(results):
    print("===== Detailed Cost Breakdown =====")
    for r in results:
        print()
        print("=" * 70)
        print(f"PLAN: {r['plan']}")
        print("=" * 70)
        print(f"Explanation   : {r['explanation']}")
        print(f"#inst         : {fmt_int(r['cpu'])}")
        print(f"#ios          : {fmt_int(r['ios'])}")
        print(f"#msgs         : {fmt_int(r['msgs'])}")
        print(f"#bytes        : {fmt_int(r['bytes'])}")
        print("-" * 70)
        print(f"CPU Cost      : {r['cpu_cost']:,.2f}")
        print(f"I/O Cost      : {r['io_cost']:,.2f}")
        print(f"Message Cost  : {r['msg_cost']:,.2f}")
        print(f"Transfer Cost : {r['transfer_cost']:,.2f}")
        print("-" * 70)
        print(f"Total Cost    : {r['total_cost']:,.2f}")
        print(f"Runtime       : {r['runtime']:.3f}s")
    print()


def print_reduction_analysis(results):
    ship = next(r for r in results if r["plan"] == "Ship Whole Posts Table")
    semi = next(r for r in results if r["plan"] == "Semi Join")

    saved = ship["bytes"] - semi["bytes"]
    reduction = ship["bytes"] / semi["bytes"] if semi["bytes"] else float("inf")
    posts_reduction = METADATA["posts_card"] / semi["matched_posts"] if semi["matched_posts"] else float("inf")

    print("===== Semi-Join Reduction Analysis =====")
    print(f"Original Users                 : {METADATA['users_card']:,} records")
    print(f"Selected Users                 : {semi['filtered_users']:,} records")
    print(f"Original Posts                 : {METADATA['posts_card']:,} records")
    print(f"Matching Posts after Semi-Join : {semi['matched_posts']:,} records")
    print(f"Posts reduction factor         : {posts_reduction:.2f}x")
    print()
    print(f"Join-key bytes SiteA -> SiteB  : {semi['bytes_user_ids']:,} bytes")
    print(f"Matching Posts SiteB -> SiteA  : {semi['bytes_posts']:,} bytes")
    print(f"Ship-Whole-Table transfer      : {ship['bytes']:,} bytes")
    print(f"Semi-Join transfer             : {semi['bytes']:,} bytes")
    print(f"Network bytes saved            : {saved:,} bytes")
    print(f"Network transfer reduction     : {reduction:.2f}x")
    print()


def print_tradeoff(best_cost, best_runtime):
    print("===== Response Time vs Total Cost =====")
    print(f"Best by Total Cost    : {best_cost['plan']}")
    print(f"Best by Response Time : {best_runtime['plan']}")
    print()
    if best_cost["plan"] != best_runtime["plan"]:
        print(
            "Kết luận: plan có Total Cost thấp nhất không nhất thiết có Response Time thấp nhất. "
            "Parallel Semi Join dùng nhiều messages hơn, nên total cost tăng, nhưng có thể phản hồi nhanh hơn nhờ parallelism."
        )
    else:
        print(
            "Kết luận: cùng một plan đang tốt nhất theo cả Total Cost và Response Time trong cấu hình hiện tại."
        )
    print()
    print("Ghi chú lý thuyết:")
    print("- Semi-Join tốt khi selection giảm mạnh số tuple cần truyền qua mạng.")
    print("- Ship-Whole-Table có thể chấp nhận được khi bảng cần gửi nhỏ hoặc latency quan trọng hơn bandwidth.")
    print("- Parallelism thường giảm response time nhưng có thể làm tăng total cost do thêm messages và overhead.")
    print()


def main():
    print("=" * 100)
    print("COST-BASED OPTIMIZER PROTOTYPE - SOCIAL MEDIA")
    print("=" * 100)

    print_query()
    print_metadata()
    print_decomposition()

    plans = [
        ShipWholeTable(),
        SemiJoin(),
        ParallelSemiJoin(),
    ]

    results = []

    for plan in plans:
        result = plan.estimate(
            metadata=METADATA,
            cost=COST,
            selectivity=SELECTIVITY,
        )

        result["runtime"] = simulate_runtime(result)
        results.append(result)

    print_table(results)
    print_detailed_breakdown(results)
    print_reduction_analysis(results)

    best_cost = choose_lowest_cost(results)
    best_runtime = choose_fastest(results)

    print_tradeoff(best_cost, best_runtime)


if __name__ == "__main__":
    main()
