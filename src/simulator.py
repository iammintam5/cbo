def simulate_runtime(result):
    """Mô phỏng response time có logic hệ thống.

    Đây không phải benchmark thật. Mục tiêu là minh họa trade-off:
    - CPU càng nhiều thì lâu hơn.
    - I/O càng nhiều thì lâu hơn.
    - Bytes truyền mạng càng lớn thì lâu hơn.
    - Messages càng nhiều thì latency cao hơn.
    - Parallel Semi Join giảm response time nhờ parallelism, dù total cost không nhất thiết thấp nhất.
    """
    cpu_rate = 3_000_000          # logical instructions / second
    io_rate = 100_000             # page I/O / second
    bandwidth = 100_000_000       # bytes / second
    latency_per_msg = 0.03        # seconds / message

    cpu_time = result["cpu"] / cpu_rate
    io_time = result["ios"] / io_rate
    network_time = result["bytes"] / bandwidth
    latency_time = result["msgs"] * latency_per_msg

    runtime = cpu_time + io_time + network_time + latency_time

    if result["plan"] == "Parallel Semi Join":
        runtime = (cpu_time / result.get("parallel_factor", 4)) + io_time + network_time + latency_time

    return runtime
