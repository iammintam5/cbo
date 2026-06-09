def calculate_cost(cpu_inst, ios, msgs, bytes_sent, cost):
    """Tính cost theo công thức đề bài.

    Total_Cost = C_cpu * #inst + C_io * #ios + C_msg * #msgs + C_tr * #bytes
    """
    cpu_cost = cpu_inst * cost["C_cpu"]
    io_cost = ios * cost["C_io"]
    msg_cost = msgs * cost["C_msg"]
    transfer_cost = bytes_sent * cost["C_tr"]

    total_cost = cpu_cost + io_cost + msg_cost + transfer_cost

    return {
        "cpu_cost": cpu_cost,
        "io_cost": io_cost,
        "msg_cost": msg_cost,
        "transfer_cost": transfer_cost,
        "total_cost": total_cost,
    }
